from typing import Any

from fastapi import APIRouter
from sqlalchemy import select

from app import catalogue
from app.db import Db
from app.models import Review
from app.scorecards import scorecard
from app.session import CurrentSession
from app.skills import load
from engine.skill import CLASSES, Skill, next_item

router = APIRouter(tags=["skills"])


@router.get("/skills")
def skills(db: Db, session_id: CurrentSession) -> dict[str, Any]:
    state = load(db, session_id)
    history = db.scalars(
        select(Review)
        .where(Review.session_id == session_id, Review.status == "graded")
        .order_by(Review.created_at)
    )
    titles = {x["id"]: x["title"] for x in catalogue.listing()}
    return {
        "classes": [
            {"flaw_class": c, "rating": round(state.get(c, Skill()).rating),
             "attempts": state.get(c, Skill()).attempts}
            for c in CLASSES
        ],
        "history": [
            {"review_id": str(r.id), "item_id": r.item_id, "title": titles.get(r.item_id, r.item_id),
             "recall": card["recall"], "score": card["score"]}
            for r in history
            for card in [scorecard(r)]
        ],
    }  # fmt: skip


@router.get("/next")
def next_paper(db: Db, session_id: CurrentSession) -> dict[str, Any]:
    done = set(db.scalars(select(Review.item_id).where(Review.session_id == session_id)))
    flaws = {k: v.flaws for k, v in catalogue.items().items()}
    found = {k: catalogue.findability(k) for k in flaws}
    choice = next_item(flaws, load(db, session_id), done, found)
    if choice is None:
        return {"item": None}
    item = next(x for x in catalogue.listing() if x["id"] == choice.item_id)
    return {
        "item": item, "expected_recall": round(choice.expected_recall, 2), "weakest": choice.weakest,
    }  # fmt: skip
