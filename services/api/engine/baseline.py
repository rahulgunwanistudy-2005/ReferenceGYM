"""Blind AI reviewers: how many of the planted flaws does a language model find?

A reviewer sees only the seeded paper as plain text. Its comments are graded by exactly the same
grader as a student's.
"""

import re
from dataclasses import dataclass

from pydantic import Field

from engine.builder import PracticeItem
from engine.docmodel import Doc
from engine.grader import Comment, Grader, Scorecard
from engine.llm import LLM
from engine.llm.client import Schema
from engine.render import plain_text

PROMPTS = {
    "plain": "You are a peer reviewer. Read the paper and list its most serious problems. "
    "For each, quote the passage word for word and explain the problem.",
    "checklist": "You are a careful methods reviewer. Recompute statistics and percentages, compare "
    "the abstract with the body, check that every promised outcome is reported, and look for "
    "information that should be in the paper but is missing. For each problem, quote the closest "
    "passage word for word and explain the problem.",
}
MAX_COMMENTS = 12


class ReviewComment(Schema):
    quote: str
    comment: str


class ReviewOutput(Schema):
    comments: list[ReviewComment] = Field(max_length=MAX_COMMENTS)


@dataclass(frozen=True, slots=True)
class BaselineRun:
    item_id: str
    model: str
    prompt: str
    comments: list[Comment]
    card: Scorecard
    cost_usd: float
    seconds: float


def _norm(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def locate(doc: Doc, quote: str) -> tuple[str, ...]:
    """The leaves a quote comes from, or none when it is not in the paper."""
    needle = _norm(quote)
    if len(needle) < 12:
        return ()
    return tuple(
        x.id
        for x in doc.leaves
        if x.kind != "cell"
        and (needle in _norm(x.text) or (len(x.text) > 40 and _norm(x.text) in needle))
    )


def run(item: PracticeItem, llm: LLM, prompt: str, grader: Grader) -> BaselineRun:
    done = llm.complete(PROMPTS[prompt], plain_text(item.doc), ReviewOutput)
    comments = [
        Comment(f"ai{i}", c.comment, locate(item.doc, c.quote), c.quote)
        for i, c in enumerate(done.value.comments, 1)
    ]
    card = grader.grade(item.doc, item.flaws, comments)
    return BaselineRun(item.id, llm.model, prompt, comments, card, done.cost_usd, done.seconds)


def findability(item: PracticeItem, cards: list[Scorecard]) -> dict[str, float]:
    """Share of blind reviewers that caught each flaw (a partial catch counts half)."""
    credit = {"caught": 1.0, "partial": 0.5, "missed": 0.0}
    out = {}
    for flaw in item.flaws:
        seen = [g for c in cards for g in c.grades if g.flaw_id == flaw.id and not g.abstained]
        if seen:
            out[flaw.id] = sum(credit[g.verdict] for g in seen) / len(seen)
    return out
