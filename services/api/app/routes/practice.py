from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app import catalogue
from app.db import Db
from app.models import Review
from app.session import CurrentSession

router = APIRouter(prefix="/practice", tags=["practice"])


@router.get("")
def list_practice() -> list[dict[str, Any]]:
    return catalogue.listing()


@router.get("/{item_id}")
def read_paper(item_id: str) -> dict[str, Any]:
    return catalogue.paper(item_id)


def _require_submission(db: Session, session_id: CurrentSession, item_id: str) -> None:
    catalogue.item(item_id)
    graded = (
        Review.session_id == session_id, Review.item_id == item_id, Review.status == "graded"
    )  # fmt: skip
    if session_id is None or not db.scalar(select(exists().where(*graded))):
        raise HTTPException(403, "Submit a review of this paper first.")


@router.get("/{item_id}/ledger")
def ledger(item_id: str, db: Db, session_id: CurrentSession) -> list[dict[str, Any]]:
    _require_submission(db, session_id, item_id)
    return catalogue.ledger(item_id)


@router.get("/{item_id}/ai-baseline")
def ai_baseline(item_id: str, db: Db, session_id: CurrentSession) -> dict[str, Any]:
    _require_submission(db, session_id, item_id)
    saved = catalogue.baseline()["items"].get(item_id)
    return {"status": "ready", **saved} if saved else {"status": "not_run"}
