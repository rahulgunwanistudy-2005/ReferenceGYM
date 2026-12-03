"""The grading cascade: cheap matcher first, LLM judge only when the matcher is unsure."""

import re
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from engine.builder import Flaw
from engine.docmodel import Doc
from engine.grader.extras import classify
from engine.grader.features import key_values, topic_hits
from engine.grader.judge import Judge
from engine.grader.matcher import LABELS, Matcher, load_matcher
from engine.grader.sanitize import REMOVED, clean, defuse
from engine.grader.scoring import score
from engine.grader.types import Comment, FlawGrade, Scorecard

Progress = Callable[[str, dict[str, Any]], None]


def _ignore(stage: str, detail: dict[str, Any]) -> None:
    return None


def prepare(comments: list[Comment]) -> list[Comment]:
    """Cleaned comments, without any that were nothing but instructions to the grader."""
    cleaned = [replace(c, text=clean(c.text), quote=clean(c.quote)) for c in comments]
    return [c for c in cleaned if defuse(c.text).replace(REMOVED, "").strip()]


def _best_quote(comment: Comment, flaw: Flaw) -> str:
    """The sentence of the comment that says most about the flaw, word for word."""
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", comment.text) if s.strip()]
    return max(sentences, key=lambda s: topic_hits(flaw.operator, s), default=comment.text)


def _explanation(flaw: Flaw, comment: Comment) -> int:
    numbers = set(re.findall(r"\d*\.?\d+", comment.text))
    evidence = any(v.lstrip("0") in {n.lstrip("0") for n in numbers} for v in key_values(flaw))
    hits = topic_hits(flaw.operator, comment.text)
    return 2 if hits and (evidence or hits >= 3) else 1 if hits else 0


class Grader:
    def __init__(self, judge: Judge | None = None, matcher: Matcher | None = None) -> None:
        self._judge = judge
        self._matcher = matcher or load_matcher()

    def _stage_one(self, flaw: Flaw, comments: list[Comment], doc: Doc) -> FlawGrade:
        """The most favourable comment decides; the model's certainty is kept."""
        if not comments:
            return FlawGrade(flaw.id, "missed", reasoning="No comments.", method="matcher")
        scored = [(c, self._matcher.probabilities(flaw, c, doc)) for c in comments]
        comment, p = max(scored, key=lambda x: float(x[1][2] + 0.5 * x[1][1]))
        label = int(p.argmax())
        verdict = LABELS[label]
        if verdict == "missed":
            return FlawGrade(
                flaw.id, "missed", method="matcher", confidence=float(p[0]),
                reasoning="No comment is about this problem.",
            )  # fmt: skip
        return FlawGrade(
            flaw.id, verdict, _best_quote(comment, flaw), comment.id, _explanation(flaw, comment),
            "Your comment names this problem." if verdict == "caught"
            else "Your comment is close, but does not say what is wrong.",
            "matcher", float(p[label]),
        )  # fmt: skip

    def grade(
        self,
        doc: Doc,
        flaws: tuple[Flaw, ...],
        comments: list[Comment],
        progress: Progress = _ignore,
    ) -> Scorecard:
        comments = prepare(comments)
        calls_before = len(self._judge.calls) if self._judge else 0
        progress("matching", {"comments": len(comments), "flaws": len(flaws)})
        first = [self._stage_one(f, comments, doc) for f in flaws]
        unsure = [i for i, g in enumerate(first) if g.confidence < self._matcher.sure]
        progress("judging", {"sure": len(flaws) - len(unsure), "unsure": len(unsure)})
        grades = list(first)
        for done, i in enumerate(unsure, 1):
            grades[i] = self._second_opinion(flaws[i], comments, first[i])
            progress("judging", {"done": done, "unsure": len(unsure)})
        progress("scoring", {})
        used = {g.comment_id for g in grades if g.comment_id}
        extras = [classify(doc, c, self._judge) for c in comments if c.id not in used]
        card = score(flaws, grades, extras)
        stats = self._stats(len(flaws), len(unsure), calls_before)
        progress("coaching", {"missed": sum(g.verdict == "missed" for g in grades)})
        return replace(card, stats=stats)

    def _second_opinion(self, flaw: Flaw, comments: list[Comment], first: FlawGrade) -> FlawGrade:
        if self._judge is not None:
            return self._judge.grade(flaw, comments)
        return replace(
            first, abstained=True,
            reasoning="The matcher was not sure and no AI judge is connected.",
        )  # fmt: skip

    def _stats(self, flaws: int, unsure: int, calls_before: int) -> dict[str, Any]:
        calls = self._judge.calls[calls_before:] if self._judge else []
        return {
            "flaws": flaws,
            "sent_to_judge": unsure if self._judge else 0,
            "judge_model": self._judge.model if self._judge else None,
            "llm_calls": len(calls),
            "cached_calls": sum(c[3] for c in calls),
            "input_tokens": sum(c[0] for c in calls),
            "output_tokens": sum(c[1] for c in calls),
            "cost_usd": round(sum(c[2] for c in calls), 6),
        }
