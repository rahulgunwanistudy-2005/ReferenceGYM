"""One interface over every model provider: validated output, retries, fallback and a cache."""

import hashlib
import json
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, ValidationError


class LLMError(RuntimeError):
    """The model could not produce a valid answer. Callers abstain rather than guess."""


class RateLimited(LLMError):
    """The provider refused for quota or rate. Retrying it now would only waste time."""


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
    """Asks each provider in turn until one gives a valid answer.

    A free tier that is rate limited hands over to the next provider at once; other failures are
    retried with backoff first. Answers are cached per provider and model.
    """

    def __init__(
        self,
        providers: Provider | Sequence[Provider],
        cache: Cache,
        attempts: int = 3,
        backoff: float = 1.0,
    ) -> None:
        self._providers = list(providers) if isinstance(providers, Sequence) else [providers]
        if not self._providers:
            raise ValueError("at least one provider is needed")
        self._cache = cache
        self._attempts = attempts
        self._backoff = backoff

    @property
    def model(self) -> str:
        """The first choice; a completion names the model that actually answered."""
        return self._providers[0].model

    @property
    def models(self) -> list[str]:
        return [p.model for p in self._providers]

    def complete[T: BaseModel](self, system: str, prompt: str, output: type[T]) -> Completion[T]:
        schema = output.model_json_schema()
        keys = [cache_key(p, system, prompt, schema) for p in self._providers]
        started = time.monotonic()
        for provider, key in zip(self._providers, keys, strict=True):
            hit = self._cache.get(key)
            if hit is not None:
                value = output.model_validate_json(hit.text)
                return self._completion(provider, value, hit, True, started)
        errors: list[LLMError] = []
        for provider, key in zip(self._providers, keys, strict=True):
            try:
                value, response = self._ask(provider, system, prompt, schema, output)
            except LLMError as e:
                errors.append(e)
                continue
            self._cache.put(key, provider.model, response)
            return self._completion(provider, value, response, False, started)
        message = " | ".join(
            f"{p.model}: {e}" for p, e in zip(self._providers, errors, strict=True)
        )
        if all(isinstance(e, RateLimited) for e in errors):
            raise RateLimited(f"every provider is rate limited. {message}")
        raise LLMError(f"no provider gave a valid answer. {message}")

    def _ask[T: BaseModel](
        self, provider: Provider, system: str, prompt: str, schema: dict[str, Any], output: type[T]
    ) -> tuple[T, RawResponse]:
        error: Exception | None = None
        for attempt in range(self._attempts):
            if attempt:
                time.sleep(self._backoff * 2 ** (attempt - 1))
            try:
                response = provider.generate(system, prompt, schema)
                return output.model_validate_json(response.text), response
            except RateLimited:
                raise
            except (ValidationError, LLMError) as e:
                error = e
        raise LLMError(str(error)) from error

    @staticmethod
    def _completion[T: BaseModel](
        provider: Provider, value: T, response: RawResponse, cached: bool, started: float
    ) -> Completion[T]:
        price_in, price_out = provider.price
        cost = (response.input_tokens * price_in + response.output_tokens * price_out) / 1e6
        return Completion(
            value, provider.model, response.input_tokens, response.output_tokens,
            0.0 if cached else cost, cached, time.monotonic() - started,
        )  # fmt: skip
