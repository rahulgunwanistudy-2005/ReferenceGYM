"""Anonymous sessions: one random id in a cookie, nothing else."""

from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, Response

from app.db import Db
from app.models import Visitor
from app.settings import settings

COOKIE = "rg_session"
ONE_YEAR = 60 * 60 * 24 * 365


def current(db: Db, rg_session: Annotated[str | None, Cookie()] = None) -> UUID | None:
    """The caller's session, or None when they have none yet."""
    try:
        session_id = UUID(rg_session or "")
    except ValueError:
        return None
    return session_id if db.get(Visitor, session_id) else None


def ensure(
    db: Db, response: Response, session_id: Annotated[UUID | None, Depends(current)]
) -> UUID:
    """The caller's session, created on their first submission."""
    if session_id:
        return session_id
    visitor = Visitor()
    db.add(visitor)
    db.flush()
    response.set_cookie(
        COOKIE, str(visitor.id), max_age=ONE_YEAR, httponly=True, samesite="lax",
        secure=settings().secure_cookies,
    )  # fmt: skip
    return visitor.id


CurrentSession = Annotated[UUID | None, Depends(current)]
OwnSession = Annotated[UUID, Depends(ensure)]
