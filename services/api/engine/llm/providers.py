"""Adapters for Gemini, Claude and any OpenAI-compatible API, and the chain built from settings.

Free tiers (Groq, OpenRouter's `:free` models, Mistral, a local Ollama) all speak the OpenAI chat
completions protocol, so one adapter covers them.
"""

import json
from collections.abc import Mapping
from typing import Any

import anthropic
import httpx
from google import genai
from google.genai import errors, types

from engine.llm.client import LLMError, Provider, RateLimited, RawResponse

# USD per million tokens (input, output), from the providers' pricing pages on Dec 3, 2026.
PRICES: dict[str, tuple[float, float]] = {
    "gemini-4-hydrogen": (1.50, 7.50),
    "claude-opus-5-5": (4.00, 20.00),
}
_TIMEOUT_SECONDS = 90
_LOCAL_TIMEOUT_SECONDS = 600  # a laptop reading a whole paper is slow


class GeminiProvider:
    """Gemini 4 ignores temperature, so only the thinking level is set."""

    def __init__(self, api_key: str, model: str, thinking_level: str = "low") -> None:
        options = types.HttpOptions(timeout=_TIMEOUT_SECONDS * 1000)
        self._client = genai.Client(api_key=api_key, http_options=options)
        self.model = model
        self.params: dict[str, Any] = {"thinking_level": thinking_level}
        self.price = PRICES.get(model, (0.0, 0.0))

    def generate(self, system: str, prompt: str, schema: dict[str, Any]) -> RawResponse:
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=schema,
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel(self.params["thinking_level"].upper())
            ),
        )
        try:
            response = self._client.models.generate_content(
                model=self.model, contents=prompt, config=config
            )
        except errors.APIError as e:
            raise (RateLimited if e.code == 429 else LLMError)(str(e)) from e
        except httpx.TransportError as e:
            raise LLMError(str(e)) from e
        if not response.text:
            raise LLMError("empty response")
        usage = response.usage_metadata
        return RawResponse(
            response.text,
            (usage.prompt_token_count or 0) if usage else 0,
            (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0) if usage else 0,
        )


class ClaudeProvider:
    def __init__(self, api_key: str, model: str, effort: str = "low") -> None:
        self._client = anthropic.Anthropic(api_key=api_key, timeout=_TIMEOUT_SECONDS)
        self.model = model
        self.params: dict[str, Any] = {"effort": effort}
        self.price = PRICES.get(model, (0.0, 0.0))

    def generate(self, system: str, prompt: str, schema: dict[str, Any]) -> RawResponse:
        try:
            response = self._client.beta.messages.create(
                model=self.model,
                max_tokens=16_000,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_config={
                    "effort": self.params["effort"],
                    "format": {"type": "json_schema", "schema": schema},
                },
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.RateLimitError as e:
            raise RateLimited(str(e)) from e
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            raise LLMError(str(e)) from e
        if response.stop_reason == "refusal":
            raise LLMError("the model declined to answer")
        text = "".join(block.text for block in response.content if block.type == "text")
        return RawResponse(text, response.usage.input_tokens, response.usage.output_tokens)


class OpenAICompatibleProvider:
    """Any server with an OpenAI-style /chat/completions endpoint.

    Structured output support varies between hosts, so the schema goes in the system prompt, the
    host is asked for a JSON object, and the caller validates what comes back. Where the host can
    hold the model to a schema as it writes, `enforce_schema` asks for that too.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout: float = _TIMEOUT_SECONDS,
        enforce_schema: bool = False,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
            transport=transport,
        )
        self.model = model
        self.params: dict[str, Any] = {"base_url": base_url.rstrip("/")}
        if enforce_schema:
            self.params["enforce_schema"] = True
        self.price = PRICES.get(model, (0.0, 0.0))

    def generate(self, system: str, prompt: str, schema: dict[str, Any]) -> RawResponse:
        instructions = (
            f"{system}\n\nAnswer with a single JSON object and nothing else. It must match this "
            f"JSON Schema:\n{json.dumps(schema)}"
        )
        response_format: dict[str, Any] = {"type": "json_object"}
        if self.params.get("enforce_schema"):
            response_format = {
                "type": "json_schema",
                "json_schema": {"name": "answer", "strict": True, "schema": schema},
            }
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": prompt},
            ],
            "response_format": response_format,
        }
        try:
            response = self._client.post("/chat/completions", json=body)
        except httpx.TransportError as e:
            raise LLMError(str(e)) from e
        if response.status_code in (402, 429):
            raise RateLimited(f"{response.status_code}: {response.text[:200]}")
        if response.status_code != 200:
            raise LLMError(f"{response.status_code}: {response.text[:200]}")
        data = response.json()
        try:
            text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError(f"unexpected response: {str(data)[:200]}") from e
        usage = data.get("usage") or {}
        return RawResponse(
            _json_object(text), usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        )


def _json_object(text: str) -> str:
    """The JSON object in a reply, without the code fences or preamble some models add."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise LLMError("no JSON object in the reply")
    return text[start : end + 1]


# name: (base URL, the setting that holds its key). Free tiers as of Dec 2026 are listed in
# docs/DEPENDENCIES.md; any other OpenAI-compatible host works through "custom".
OPENAI_COMPATIBLE: dict[str, tuple[str, str]] = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "mistral": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
}


def chain(spec: str, env: Mapping[str, str]) -> list[Provider]:
    """Providers for "name:model, name:model, ...", in order, skipping any with no key set.

    Names: gemini, claude, groq, openrouter, mistral, ollama (OLLAMA_URL, no key) and custom
    (CUSTOM_LLM_URL and CUSTOM_LLM_KEY). The model is everything after the first colon, so
    OpenRouter ids such as "google/gemma-4-31b-it:free" work as written.
    """
    out: list[Provider] = []
    for entry in filter(None, (x.strip() for x in spec.split(","))):
        name, sep, model = entry.partition(":")
        if not sep or not model:
            raise ValueError(f"expected provider:model, got {entry!r}")
        provider = _one(name.strip().lower(), model.strip(), env)
        if provider is not None:
            out.append(provider)
    return out


def _one(name: str, model: str, env: Mapping[str, str]) -> Provider | None:
    if name == "gemini":
        key = env.get("GEMINI_API_KEY", "")
        return GeminiProvider(key, model) if key else None
    if name == "claude":
        key = env.get("ANTHROPIC_API_KEY", "")
        return ClaudeProvider(key, model) if key else None
    if name == "ollama":
        url = env.get("OLLAMA_URL", "")
        if not url:
            return None
        return OpenAICompatibleProvider(
            url, "ollama", model, timeout=_LOCAL_TIMEOUT_SECONDS, enforce_schema=True
        )
    if name == "custom":
        url = env.get("CUSTOM_LLM_URL", "")
        return OpenAICompatibleProvider(url, env.get("CUSTOM_LLM_KEY", ""), model) if url else None
    if name in OPENAI_COMPATIBLE:
        url, key_name = OPENAI_COMPATIBLE[name]
        key = env.get(key_name, "")
        return OpenAICompatibleProvider(url, key, model) if key else None
    raise ValueError(f"unknown provider {name!r}")
