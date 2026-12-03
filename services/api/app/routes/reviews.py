import asyncio
import json
from collections.abc import AsyncIterator
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StringConstraints, model_validator
from sqlalchemy import select

from app.catalogue import findability, item, paper
from app.db import Db, transaction
from app.jobs import enqueue
from app.models import Review, ReviewComment, ReviewEvent
from app.ratelimit import limit_submissions
from app.scorecards import flaw_grade, scorecard
from app.session import CurrentSession, OwnSession
from app.skills import learn
from engine.grader.sanitize import MAX_REVIEW_CHARS

router = APIRouter(prefix="/reviews", tags=["reviews"])

POLL_SECONDS = 0.4
STREAM_SECONDS = 120
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_REVIEW_CHARS)
]


class CommentIn(BaseModel):
    text: Text
    quote: str = Field("", max_length=2_000)
    leaf_ids: list[Annotated[str, StringConstraints(max_length=80)]] = Field([], max_length=40)


class ReviewIn(BaseModel):
    practice_id: str
    comments: list[CommentIn] = Field(min_length=1, max_length=40)
    seconds_spent: int | None = Field(None, ge=0, le=24 * 3600)

    @model_validator(mode="after")
    def within_limit(self) -> "ReviewIn":
        if sum(len(c.text) for c in self.comments) > MAX_REVIEW_CHARS:
            raise ValueError(f"a review can be at most {MAX_REVIEW_CHARS} characters")
        return self


@router.post("", status_code=202, dependencies=[Depends(limit_submissions)])
def submit(body: ReviewIn, db: Db, session_id: OwnSession) -> dict[str, str]:
    practice = item(body.practice_id)
    review = Review(
        session_id=session_id, item_id=practice.id, seconds_spent=body.seconds_spent,
        content_sha=paper(practice.id)["content_sha"],
        comments=[
            ReviewComment(
                position=i, text=c.text, quote=c.quote,
                leaf_ids=[x for x in c.leaf_ids if x in practice.doc],
            )
            for i, c in enumerate(body.comments, 1)
        ],
    )  # fmt: skip
    db.add(review)
    db.flush()
    enqueue(db, review.id)
    return {"review_id": str(review.id)}


def owned(review_id: UUID, db: Db, session_id: CurrentSession) -> Review:
    review = db.get(Review, review_id)
    if review is None or review.session_id != session_id:
        raise HTTPException(404, "No such review.")
    return review


Owned = Annotated[Review, Depends(owned)]


def _events_after(review_id: UUID, last: int) -> list[tuple[int, str, dict[str, Any]]]:
    with transaction() as db:
        rows = db.scalars(
            select(ReviewEvent)
            .where(ReviewEvent.review_id == review_id, ReviewEvent.id > last)
            .order_by(ReviewEvent.id)
        )
        return [(r.id, r.stage, r.detail) for r in rows]


@router.get("/{review_id}/events")
def events(review: Owned, request: Request) -> Response:
    """Server-sent events: matching, judging, scoring, coaching, then done or failed."""
    header = request.headers.get("last-event-id", "0")
    start, review_id = int(header) if header.isdigit() else 0, review.id

    async def stream() -> AsyncIterator[str]:
        last = start
        for _ in range(int(STREAM_SECONDS / POLL_SECONDS)):
            for last, stage, detail in await run_in_threadpool(_events_after, review_id, last):  # noqa: B020
                yield f"id: {last}\nevent: {stage}\ndata: {json.dumps(detail)}\n\n"
                if stage in ("done", "failed"):
                    return
            yield ": waiting\n\n"
            await asyncio.sleep(POLL_SECONDS)

    headers = {"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"}
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)


@router.get("/{review_id}/grade")
def grade(review: Owned, response: Response) -> dict[str, Any]:
    if review.status != "graded":
        response.status_code = 202
        return {"status": review.status}
    return {"status": "graded", **scorecard(review)}


class Override(BaseModel):
    verdict: Literal["caught", "partial", "missed"]


@router.post("/{review_id}/flaws/{flaw_id}/override")
def override(flaw_id: str, body: Override, review: Owned, db: Db) -> dict[str, Any]:
    """A person settles what the grader would not. Only abstentions can be overridden."""
    row = next((g for g in review.grades if g.flaw_id == flaw_id), None)
    if row is None:
        raise HTTPException(404, "No such flaw.")
    if not row.abstained and not row.overridden:
        raise HTTPException(409, "The grader was sure about this one.")
    first_time = not row.overridden
    row.verdict, row.abstained, row.overridden, row.method = body.verdict, False, True, "human"
    if first_time:
        flaws = item(review.item_id).flaws
        learn(db, review.session_id, flaws, [flaw_grade(row)], findability(review.item_id))
    return {"status": "graded", **scorecard(review)}
