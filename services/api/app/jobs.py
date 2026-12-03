"""A job queue in one Postgres table. Workers claim rows with SKIP LOCKED, so any number can run."""

import logging
import threading
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.catalogue import findability, item
from app.db import transaction
from app.llm import judge
from app.models import Grade, Job, Review, ReviewEvent
from app.skills import learn
from engine.grader import Comment, Grader
from engine.grader.types import FlawGrade

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 3
STALE = timedelta(minutes=5)
IDLE_SECONDS = 1.0


def enqueue(db: Session, review_id: UUID) -> None:
    db.add(Job(review_id=review_id))


def emit(review_id: UUID, stage: str, detail: dict[str, Any]) -> None:
    """Committed at once, so a browser sees progress while grading is still running."""
    with transaction() as db:
        db.add(ReviewEvent(review_id=review_id, stage=stage, detail=detail))


def claim() -> tuple[int, UUID, int] | None:
    """Take the oldest waiting job, or one whose worker died."""
    now = datetime.now(UTC)
    abandoned = (Job.status == "running") & (Job.started_at < now - STALE)
    with transaction() as db:
        job = db.scalar(
            select(Job)
            .where(or_(Job.status == "queued", abandoned))
            .order_by(Job.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if job is None:
            return None
        job.status, job.started_at, job.attempts = "running", now, job.attempts + 1
        return job.id, job.review_id, job.attempts


def grade_review(review_id: UUID) -> None:
    with transaction() as db:
        review = db.get_one(Review, review_id)
        practice = item(review.item_id)
        comments = [
            Comment(f"c{c.position}", c.text, tuple(c.leaf_ids), c.quote) for c in review.comments
        ]
    card = Grader(judge()).grade(
        practice.doc, practice.flaws, comments, lambda stage, detail: emit(review_id, stage, detail)
    )
    with transaction() as db:
        review = db.get_one(Review, review_id)
        review.extras = [
            {"comment_id": e.comment_id, "kind": e.kind, "reason": e.reason} for e in card.extras
        ]
        review.stats, review.status = card.stats, "graded"
        for g in card.grades:
            db.merge(_row(review_id, g))
        learn(db, review.session_id, practice.flaws, card.grades, findability(practice.id))
    emit(review_id, "done", {})


def _row(review_id: UUID, g: FlawGrade) -> Grade:
    return Grade(
        review_id=review_id, flaw_id=g.flaw_id, verdict=g.verdict, quote=g.quote,
        comment_id=g.comment_id, explanation=g.explanation, reasoning=g.reasoning,
        method=g.method, confidence=g.confidence, abstained=g.abstained,
    )  # fmt: skip


def _finish(job_id: int, status: str, error: str = "") -> None:
    with transaction() as db:
        db.execute(update(Job).where(Job.id == job_id).values(status=status, error=error))


def run_one() -> bool:
    """Process one job. Returns False when there is nothing to do."""
    claimed = claim()
    if claimed is None:
        return False
    job_id, review_id, attempt = claimed
    try:
        grade_review(review_id)
    except Exception as error:
        log.exception("grading %s failed (attempt %d)", review_id, attempt)
        if attempt < MAX_ATTEMPTS:
            _finish(job_id, "queued", repr(error))
        else:
            _finish(job_id, "failed", repr(error))
            with transaction() as db:
                db.get_one(Review, review_id).status = "failed"
            emit(review_id, "failed", {})
    else:
        _finish(job_id, "done")
    return True


def run_forever(stop: threading.Event) -> None:
    while not stop.is_set():
        try:
            busy = run_one()
        except Exception:
            log.exception("worker loop error")
            busy = False
        if not busy:
            stop.wait(IDLE_SECONDS)
