"""The grading cascade: cheap matcher first, LLM judge only when the matcher is unsure."""

import re
from collections.abc import Callable
from dataclasses import replace
from functools import lru_cache
from itertools import pairwise
from typing import Any

import numpy as np

from engine.builder import Flaw
from engine.docmodel import Doc
from engine.grader.extras import classify
from engine.grader.features import grounded, key_values, topic_hits
from engine.grader.judge import Judge
from engine.grader.matcher import LABELS, Matcher, load_matcher
from engine.grader.sanitize import REMOVED, clean, defuse
from engine.grader.scoring import score
from engine.grader.types import Comment, FlawGrade, Scorecard, Verdict
from engine.operators import OPERATORS

_WORD = re.compile(r"\w+")
_EMPTY_QUOTES = re.compile(r"[\"“”‘’'(\[]\W*[\"“”‘’')\]]")
PARTIAL, CAUGHT = LABELS.index("partial"), LABELS.index("caught")
Progress = Callable[[str, dict[str, Any]], None]


def _ignore(stage: str, detail: dict[str, Any]) -> None:
    return None


COPIED_RUN = 6
CHECKLIST_KINDS = 7


def _shingles(words: list[str]) -> set[tuple[str, ...]]:
    return {tuple(words[i : i + COPIED_RUN]) for i in range(len(words) - COPIED_RUN + 1)}


@lru_cache(maxsize=64)
def _paper_shingles(doc: Doc) -> frozenset[tuple[str, ...]]:
    return frozenset(s for leaf in doc.leaves for s in _shingles(_WORD.findall(leaf.text.lower())))


def own_words(doc: Doc, comment: Comment) -> Comment:
    """Move any run of six or more words copied from the paper out of the text and into the quote.

    Copied text still shows where the comment points, but only the reviewer's own words are read
    for what they say is wrong.
    """
    tokens = list(_WORD.finditer(comment.text))
    words = [t.group().lower() for t in tokens]
    paper = _paper_shingles(doc)
    copied = [False] * len(tokens)
    for i in range(len(tokens) - COPIED_RUN + 1):
        if tuple(words[i : i + COPIED_RUN]) in paper:
            copied[i : i + COPIED_RUN] = [True] * COPIED_RUN
    if not any(copied):
        return comment
    spans: list[tuple[int, int]] = []
    for i, token in enumerate(tokens):
        if copied[i] and i and copied[i - 1]:
            spans[-1] = (spans[-1][0], token.end())
        elif copied[i]:
            spans.append((token.start(), token.end()))
    moved = [comment.text[a:b] for a, b in spans]
    text, last = "", 0
    for a, b in spans:
        text, last = text + comment.text[last:a], b
    text = _EMPTY_QUOTES.sub(" ", text + comment.text[last:])
    text = re.sub(r"\s+", " ", text).strip(" ,;:")
    return replace(comment, text=text, quote=f"{comment.quote} {' '.join(moved)}".strip())


def prepare(comments: list[Comment], doc: Doc | None = None) -> list[Comment]:
    """Cleaned comments in the reviewer's own words, without any that only instruct the grader."""
    cleaned = [replace(c, text=clean(c.text), quote=clean(c.quote)) for c in comments]
    if doc is not None:
        cleaned = [own_words(doc, c) for c in cleaned]
    return [c for c in cleaned if defuse(c.text).replace(REMOVED, "").strip()]


def is_checklist(text: str) -> bool:
    """Naming most kinds of flaw at once is a list of guesses, not a finding."""
    return sum(topic_hits(op, text) > 0 for op in OPERATORS) >= CHECKLIST_KINDS


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def pieces(comment: Comment) -> list[Comment]:
    """A long comment often makes several points, so it is matched two sentences at a time."""
    sentences = _sentences(comment.text)
    if len(sentences) <= 3:
        return [comment]
    return [replace(comment, text=" ".join(pair)) for pair in pairwise(sentences)]


def _best_quote(comment: Comment, flaw: Flaw) -> str:
    """The sentence of the comment that says most about the flaw, word for word."""
    return max(
        _sentences(comment.text),
        key=lambda s: (topic_hits(flaw.operator, s), len(s)),
        default=comment.text,
    )


def _explanation(flaw: Flaw, comment: Comment) -> int:
    numbers = set(re.findall(r"\d*\.?\d+", comment.text))
    evidence = any(v.lstrip("0") in {n.lstrip("0") for n in numbers} for v in key_values(flaw))
    hits = topic_hits(flaw.operator, comment.text)
    return 2 if hits and (evidence or hits >= 3) else 1 if hits else 0


_REASONS: dict[Verdict, str] = {
    "caught": "Your comment names this problem.",
    "partial": "Your comment is close, but does not say what is wrong.",
    "missed": "No comment is about this problem.",
}


class Grader:
    def __init__(self, judge: Judge | None = None, matcher: Matcher | None = None) -> None:
        self._judge = judge
        self._matcher = matcher or load_matcher()

    def _stage_one(
        self, doc: Doc, flaws: tuple[Flaw, ...], comments: list[Comment]
    ) -> list[tuple[FlawGrade, bool]]:
        """Each flaw's most favourable comment decides, and whether that decision is sure.

        A sure catch must also be grounded in the flaw it is credited for. A piece of text that
        surely catches one flaw is about that flaw, so it no longer counts for the others.
        """
        parts = [x for c in comments for x in pieces(c)]
        if not parts:
            none = "The review has no comments."
            return [
                (FlawGrade(f.id, "missed", reasoning=none, method="matcher"), True) for f in flaws
            ]
        odds = np.array([[self._matcher.probabilities(f, x, doc) for x in parts] for f in flaws])
        for j, part in enumerate(parts):
            if is_checklist(part.text):
                odds[:, j] = np.eye(len(LABELS))[LABELS.index("missed")]
        caught = odds[:, :, CAUGHT]
        tied = np.array([[grounded(f, x, doc) for x in parts] for f in flaws])
        proven = np.where(tied & (caught >= self._matcher.sure["caught"]), caught, 0.0)
        owner = np.where(proven.max(axis=0) > 0, proven.argmax(axis=0), -1)
        out = []
        for i, flaw in enumerate(flaws):
            free = [j for j in range(len(parts)) if owner[j] in (-1, i)]
            if not free:
                out.append(
                    (
                        FlawGrade(
                            flaw.id, "missed", reasoning=_REASONS["missed"], method="matcher"
                        ),
                        True,
                    )
                )
                continue
            best = max(free, key=lambda j: (proven[i, j], caught[i, j] + 0.5 * odds[i, j, PARTIAL]))
            verdict, confidence, sure = self._matcher.decide(odds[i, best])
            sure = sure and (verdict != "caught" or bool(tied[i, best]))
            hit = verdict != "missed"
            grade = FlawGrade(
                flaw.id, verdict,
                _best_quote(parts[best], flaw) if hit else "",
                parts[best].id if hit else "",
                _explanation(flaw, parts[best]) if hit else 0,
                _REASONS[verdict], "matcher", confidence,
            )  # fmt: skip
            out.append((grade, sure))
        return out

    def grade(
        self,
        doc: Doc,
        flaws: tuple[Flaw, ...],
        comments: list[Comment],
        progress: Progress = _ignore,
    ) -> Scorecard:
        comments = prepare(comments, doc)
        calls_before = len(self._judge.calls) if self._judge else 0
        progress("matching", {"comments": len(comments), "flaws": len(flaws)})
        first = self._stage_one(doc, flaws, comments)
        grades = [grade for grade, _ in first]
        unsure = [i for i, (_, sure) in enumerate(first) if not sure]
        progress("judging", {"sure": len(flaws) - len(unsure), "unsure": len(unsure)})
        for done, i in enumerate(unsure, 1):
            grades[i] = self._second_opinion(flaws[i], comments, grades[i])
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
