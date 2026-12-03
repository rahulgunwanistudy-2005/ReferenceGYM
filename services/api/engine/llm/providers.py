"""Gemini (default) and Claude (alternate) adapters."""

from typing import Any

import anthropic
import httpx
from google import genai
from google.genai import errors, types

from engine.llm.client import LLMError, RawResponse

# USD per million tokens (input, output), from the providers' pricing pages on Dec 3, 2026.
PRICES: dict[str, tuple[float, float]] = {
    "gemini-4-hydrogen": (1.50, 7.50),
    "claude-opus-5-5": (4.00, 20.00),
}
_TIMEOUT_SECONDS = 90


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
        except (errors.APIError, httpx.TransportError) as e:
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
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            raise LLMError(str(e)) from e
        if response.stop_reason == "refusal":
            raise LLMError("the model declined to answer")
        text = "".join(block.text for block in response.content if block.type == "text")
        return RawResponse(text, response.usage.input_tokens, response.usage.output_tokens)
