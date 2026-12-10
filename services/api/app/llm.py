"""Connect the engine's LLM layer to this server's keys, cache and daily budget."""

from datetime import UTC, datetime, time

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.db import transaction
from app.models import CachedResponse
from app.settings import settings
from engine.grader.judge import Judge
from engine.llm import LLM
from engine.llm.client import Provider, RawResponse
from engine.llm.providers import chain


class PostgresCache:
    def get(self, key: str) -> RawResponse | None:
        with transaction() as db:
            row = db.get(CachedResponse, key)
            return RawResponse(row.text, row.input_tokens, row.output_tokens) if row else None

    def put(self, key: str, model: str, response: RawResponse) -> None:
        row = insert(CachedResponse).values(
            key=key, model=model, text=response.text,
            input_tokens=response.input_tokens, output_tokens=response.output_tokens,
        )  # fmt: skip
        with transaction() as db:
            db.execute(row.on_conflict_do_nothing())


def providers() -> list[Provider]:
    """The judge's models in order of preference; empty when no key is configured."""
    s = settings()
    return chain(s.judge_models, s.llm_env())


def _calls_today() -> int:
    midnight = datetime.combine(datetime.now(UTC).date(), time(), UTC)
    with transaction() as db:
        count = select(func.count()).where(CachedResponse.created_at >= midnight)
        return db.scalar(count) or 0


def judge() -> Judge | None:
    chosen = providers()
    if not chosen or _calls_today() >= settings().llm_daily_calls:
        return None
    return Judge(LLM(chosen, PostgresCache()))
