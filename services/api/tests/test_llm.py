"""The provider chain: fallback past rate limits, and the OpenAI-compatible adapter."""

import json
from typing import Any

import httpx
import pytest

from engine.llm import LLM, LLMError, MemoryCache, OpenAICompatibleProvider, RateLimited, chain
from engine.llm.client import RawResponse, Schema


class Answer(Schema):
    verdict: str


class Scripted:
    """Replies from a script: a dict is an answer, an exception is raised."""

    price = (0.0, 0.0)

    def __init__(self, model: str, *replies: dict[str, Any] | Exception) -> None:
        self.model = model
        self.params: dict[str, Any] = {}
        self.replies = list(replies)
        self.calls = 0

    def generate(self, system: str, prompt: str, schema: dict[str, Any]) -> RawResponse:
        self.calls += 1
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return RawResponse(json.dumps(reply), 10, 2)


def test_a_rate_limited_provider_hands_over_at_once() -> None:
    first = Scripted("free-a", RateLimited("429"))
    second = Scripted("free-b", {"verdict": "caught"})
    done = LLM([first, second], MemoryCache(), backoff=0).complete("s", "p", Answer)
    assert (done.value.verdict, done.model) == ("caught", "free-b")
    assert first.calls == 1


def test_a_broken_provider_is_retried_before_handing_over() -> None:
    first = Scripted("a", LLMError("500"), LLMError("500"), LLMError("500"))
    second = Scripted("b", {"verdict": "missed"})
    done = LLM([first, second], MemoryCache(), backoff=0).complete("s", "p", Answer)
    assert (done.model, first.calls) == ("b", 3)


def test_when_every_provider_is_limited_the_caller_can_wait() -> None:
    limited = [Scripted(m, RateLimited("429")) for m in ("a", "b")]
    with pytest.raises(RateLimited):
        LLM(limited, MemoryCache(), backoff=0).complete("s", "p", Answer)


def test_an_answer_cached_from_a_fallback_is_reused() -> None:
    cache = MemoryCache()
    LLM([Scripted("a", RateLimited("429")), Scripted("b", {"verdict": "caught"})], cache).complete(
        "s", "p", Answer
    )
    again = LLM([Scripted("a"), Scripted("b")], cache).complete("s", "p", Answer)
    assert (again.cached, again.model) == (True, "b")


def _server(status: int, body: dict[str, Any], seen: list[dict[str, Any]]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append({"url": str(request.url), "auth": request.headers["authorization"],
                     **json.loads(request.content)})  # fmt: skip
        return httpx.Response(status, json=body)

    return httpx.MockTransport(handle)


def test_the_openai_compatible_adapter_sends_the_schema_and_unwraps_the_reply() -> None:
    seen: list[dict[str, Any]] = []
    reply = {
        "choices": [{"message": {"content": 'Sure!\n```json\n{"verdict": "partial"}\n```'}}],
        "usage": {"prompt_tokens": 50, "completion_tokens": 7},
    }
    provider = OpenAICompatibleProvider(
        "https://example.test/v1/", "k", "m", transport=_server(200, reply, seen)
    )
    done = LLM(provider, MemoryCache()).complete("Grade it.", "the review", Answer)
    assert done.value.verdict == "partial"
    assert (done.input_tokens, done.output_tokens) == (50, 7)
    sent = seen[0]
    assert sent["url"] == "https://example.test/v1/chat/completions"
    assert sent["auth"] == "Bearer k"
    assert sent["response_format"] == {"type": "json_object"}
    assert '"verdict"' in sent["messages"][0]["content"]


def test_a_host_that_can_enforce_the_schema_is_asked_to() -> None:
    seen: list[dict[str, Any]] = []
    reply = {"choices": [{"message": {"content": '{"verdict": "missed"}'}}]}
    provider = OpenAICompatibleProvider(
        "https://x.test/v1", "k", "m", transport=_server(200, reply, seen), enforce_schema=True
    )
    LLM(provider, MemoryCache()).complete("s", "p", Answer)
    sent = seen[0]["response_format"]
    assert sent["type"] == "json_schema"
    assert sent["json_schema"]["schema"] == Answer.model_json_schema()


@pytest.mark.parametrize(
    ("status", "error"), [(429, RateLimited), (402, RateLimited), (500, LLMError)]
)
def test_the_adapter_reports_why_it_failed(status: int, error: type[LLMError]) -> None:
    provider = OpenAICompatibleProvider(
        "https://x.test/v1", "k", "m", transport=_server(status, {}, [])
    )
    with pytest.raises(error):
        provider.generate("s", "p", {})


def test_the_chain_skips_providers_without_a_key_and_keeps_free_model_ids() -> None:
    spec = (
        "gemini:gemini-4-hydrogen, groq:openai/gpt-oss-120b, openrouter:google/gemma-4-31b-it:free"
    )
    found = chain(spec, {"OPENROUTER_API_KEY": "k", "GROQ_API_KEY": ""})
    assert [p.model for p in found] == ["google/gemma-4-31b-it:free"]
    local = chain("ollama:qwen", {"OLLAMA_URL": "http://localhost:11434/v1"})
    assert local[0].params == {"base_url": "http://localhost:11434/v1", "enforce_schema": True}


@pytest.mark.parametrize("spec", ["groq", "nobody:model"])
def test_a_mistyped_chain_fails_loudly(spec: str) -> None:
    with pytest.raises(ValueError, match="provider"):
        chain(spec, {})
