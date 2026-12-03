"""One interface over every model provider: validated output, retries, and a response cache."""

import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, ValidationError


class LLMError(RuntimeError):
    """The model could not produce a valid answer. Callers abstain rather than guess."""


class Schema(BaseModel):
    """Base for structured output: both providers require closed objects."""

    model_config = ConfigDict(extra="forbid")


@dataclass(frozen=True, slots=True)
class RawResponse:
    text: str
    input_tokens: int
    output_tokens: int


class Provider(Protocol):
    @property
    def model(self) -> str: ...

    @property
    def params(self) -> dict[str, Any]: ...

    @property
    def price(self) -> tuple[float, float]:
        """USD per million (input, output) tokens."""
        ...

    def generate(self, system: str, prompt: str, schema: dict[str, Any]) -> RawResponse: ...


class Cache(Protocol):
    def get(self, key: str) -> RawResponse | None: ...

    def put(self, key: str, model: str, response: RawResponse) -> None: ...


class MemoryCache:
    def __init__(self) -> None:
        self._data: dict[str, RawResponse] = {}

    def get(self, key: str) -> RawResponse | None:
        return self._data.get(key)

    def put(self, key: str, model: str, response: RawResponse) -> None:
        self._data[key] = response


@dataclass(frozen=True, slots=True)
class Completion[T: BaseModel]:
    value: T
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    cached: bool
    seconds: float


def cache_key(provider: Provider, system: str, prompt: str, schema: dict[str, Any]) -> str:
    blob = json.dumps([provider.model, provider.params, system, prompt, schema], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


class LLM:
    def __init__(
        self, provider: Provider, cache: Cache, attempts: int = 3, backoff: float = 1.0
    ) -> None:
        self._provider = provider
        self._cache = cache
        self._attempts = attempts
        self._backoff = backoff

    @property
    def model(self) -> str:
        return self._provider.model

    def complete[T: BaseModel](self, system: str, prompt: str, output: type[T]) -> Completion[T]:
        schema = output.model_json_schema()
        key = cache_key(self._provider, system, prompt, schema)
        started = time.monotonic()
        hit = self._cache.get(key)
        if hit is not None:
            return self._completion(output.model_validate_json(hit.text), hit, True, started)
        error: Exception | None = None
        for attempt in range(self._attempts):
            if attempt:
                time.sleep(self._backoff * 2 ** (attempt - 1))
            try:
                response = self._provider.generate(system, prompt, schema)
                value = output.model_validate_json(response.text)
            except (ValidationError, LLMError) as e:
                error = e
                continue
            self._cache.put(key, self.model, response)
            return self._completion(value, response, False, started)
        raise LLMError(f"{self.model} gave no valid answer: {error}") from error

    def _completion[T: BaseModel](
        self, value: T, response: RawResponse, cached: bool, started: float
    ) -> Completion[T]:
        price_in, price_out = self._provider.price
        cost = (response.input_tokens * price_in + response.output_tokens * price_out) / 1e6
        return Completion(
            value, self.model, response.input_tokens, response.output_tokens,
            0.0 if cached else cost, cached, time.monotonic() - started,
        )  # fmt: skip
