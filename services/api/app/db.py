from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.settings import settings


@lru_cache
def engine() -> Engine:
    # Poolers such as Supabase's reuse connections between clients, so server-side prepared
    # statements must stay off.
    return create_engine(
        settings().database_url, pool_pre_ping=True, pool_size=5,
        connect_args={"prepare_threshold": None},
    )  # fmt: skip


@contextmanager
def transaction() -> Iterator[Session]:
    with Session(engine(), expire_on_commit=False) as db, db.begin():
        yield db


def _request_db() -> Iterator[Session]:
    with transaction() as db:
        yield db


Db = Annotated[Session, Depends(_request_db, scope="function")]
