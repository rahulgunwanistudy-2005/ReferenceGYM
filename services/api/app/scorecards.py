"""Rebuild a scorecard from stored grades, so a human override changes the score at once."""

from typing import Any

from app.catalogue import item
from app.models import Grade, Review
from engine.grader.scoring import FORMULA, score
from engine.grader.types import ExtraComment, FlawGrade


def flaw_grade(row: Grade) -> FlawGrade:
    return FlawGrade(
        row.flaw_id, row.verdict, row.quote, row.comment_id, row.explanation, row.reasoning,  # type: ignore[arg-type]
        row.method, row.confidence, row.abstained,  # type: ignore[arg-type]
    )  # fmt: skip


def scorecard(review: Review) -> dict[str, Any]:
    flaws = item(review.item_id).flaws
    extras = [ExtraComment(**e) for e in review.extras]
    card = score(flaws, [flaw_grade(g) for g in review.grades], extras)
    overridden = {g.flaw_id for g in review.grades if g.overridden}
    out = card.to_dict()
    for grade in out["grades"]:
        grade["overridden"] = grade["flaw_id"] in overridden
    return {
        **out, "stats": review.stats, "formula": FORMULA, "review_id": str(review.id),
        "item_id": review.item_id, "seconds_spent": review.seconds_spent,
        "comments": [
            {"id": f"c{c.position}", "text": c.text, "quote": c.quote, "leaf_ids": c.leaf_ids}
            for c in review.comments
        ],
    }  # fmt: skip
