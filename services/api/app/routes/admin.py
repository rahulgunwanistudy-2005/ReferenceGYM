"""Labelling for the agreement study. Labellers never see the grader's verdict."""

import hmac
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.catalogue import item
from app.db import Db
from app.models import Grade, HumanLabel, Review
from app.settings import settings

Labeller = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,20}$")]


def require_admin(x_admin_token: Annotated[str, Header()] = "") -> None:
    expected = settings().admin_token
    if not expected or not hmac.compare_digest(x_admin_token.encode(), expected.encode()):
        raise HTTPException(401, "Wrong or missing admin token.")


router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


class Label(BaseModel):
    review_id: UUID
    flaw_id: str
    labeller: Labeller
    verdict: Literal["caught", "partial", "missed"]


@router.get("/label")
def next_to_label(labeller: Labeller, db: Db) -> dict[str, Any]:
    """The oldest flaw in a graded review that this labeller has not seen."""
    seen = select(HumanLabel.review_id, HumanLabel.flaw_id).where(HumanLabel.labeller == labeller)
    done = {(r, f) for r, f in db.execute(seen)}
    pairs = db.execute(
        select(Grade.review_id, Grade.flaw_id)
        .join(Review, Review.id == Grade.review_id)
        .order_by(Review.created_at, Grade.flaw_id)
    )
    waiting = [(r, f) for r, f in pairs if (r, f) not in done]
    if not waiting:
        return {"task": None, "done": len(done), "remaining": 0}
    review_id, flaw_id = waiting[0]
    review = db.get_one(Review, review_id)
    flaw = next(f for f in item(review.item_id).flaws if f.id == flaw_id)
    return {
        "done": len(done), "remaining": len(waiting),
        "task": {
            "review_id": str(review_id), "flaw_id": flaw_id,
            "flaw": {
                "title": flaw.title, "rationale": flaw.rationale, "before": flaw.before,
                "after": flaw.after,
            },
            "comments": [{"text": c.text, "quote": c.quote} for c in review.comments],
        },
    }  # fmt: skip


@router.post("/label", status_code=204)
def save_label(body: Label, db: Db) -> None:
    if db.get(Grade, (body.review_id, body.flaw_id)) is None:
        raise HTTPException(404, "No such review or flaw.")
    row = insert(HumanLabel).values(**body.model_dump())
    db.execute(
        row.on_conflict_do_update(
            index_elements=["review_id", "flaw_id", "labeller"], set_={"verdict": body.verdict}
        )
    )


@router.get("/labels")
def export_labels(db: Db) -> list[dict[str, Any]]:
    """Every label next to the grader's verdict, with the flaw and the review that was judged."""
    rows = db.execute(
        select(HumanLabel, Grade, Review)
        .join(
            Grade, (Grade.review_id == HumanLabel.review_id) & (Grade.flaw_id == HumanLabel.flaw_id)
        )
        .join(Review, Review.id == HumanLabel.review_id)
    )
    out = []
    for label, grade, review in rows:
        flaw = next(f for f in item(review.item_id).flaws if f.id == label.flaw_id)
        out.append({
            "review_id": str(label.review_id), "item_id": review.item_id, "flaw_id": label.flaw_id,
            "labeller": label.labeller, "human": label.verdict, "grader": grade.verdict,
            "abstained": grade.abstained, "overridden": grade.overridden, "method": grade.method,
            "flaw": {
                "kind": flaw.title, "what_changed": flaw.rationale,
                "text_shown_to_reviewer": flaw.after or "(a passage was removed)",
                "original_text": flaw.before,
            },
            "comments": [c.text for c in review.comments],
        })  # fmt: skip
    return out
