"""Comments that match no planted flaw: style notes, false alarms, or fair extra points."""

import re

from engine.docmodel import Doc
from engine.extract import StatMention, stat_mentions, stats_in
from engine.grader.judge import Judge
from engine.grader.types import Comment, ExtraComment
from engine.stats import check_p

_STYLE = re.compile(
    r"\b(?:typos?|grammar|spelling|wording|rephrase|reword|formatting|font|punctuation|writing style|"
    r"hard to read|readability|run-on|sentence is (?:too )?long|capitali[sz]|hyphen|layout)\b",
    re.I,
)
_P_ACCUSATION = re.compile(
    r"(?:p[- ]?values?|\bp\s*[=<]|statistic).{0,80}(?:wrong|incorrect|inconsisten|mismatch|not match|n't match|error|impossible)"
    r"|(?:wrong|incorrect|inconsisten|mismatch|error in).{0,60}p[- ]?value",
    re.I | re.S,
)


def _cited_statistics(doc: Doc, comment: Comment) -> list[StatMention]:
    """Statistics in the pinned passages, or ones whose value the comment repeats."""
    pinned = [s for x in comment.leaf_ids if x in doc for s in stats_in(doc.leaf(x))]
    if pinned:
        return pinned
    numbers = set(re.findall(r"\d*\.\d+", comment.text))
    return [s for s in stat_mentions(doc) if s.claim.statistic.lstrip("-") in numbers]


def refute(doc: Doc, comment: Comment) -> str | None:
    """Proof that a "this p-value is wrong" accusation is false, when code can give one."""
    if not _P_ACCUSATION.search(comment.text):
        return None
    cited = _cited_statistics(doc, comment)
    if not cited or not all(check_p(s.claim).consistent for s in cited):
        return None
    shown = "; ".join(
        f"{s.raw} recomputes to p = {check_p(s.claim).recomputed:.4f}" for s in cited[:3]
    )
    return f"The statistics in that passage are consistent: {shown}."


def classify(doc: Doc, comment: Comment, judge: Judge | None) -> ExtraComment:
    proof = refute(doc, comment)
    if proof:
        return ExtraComment(comment.id, "incorrect", proof)
    if _STYLE.search(comment.text):
        return ExtraComment(comment.id, "style_only", "About wording or presentation.")
    if judge is not None:
        return judge.assess_extra(doc, comment)
    return ExtraComment(
        comment.id, "unassessed", "Not one of the planted flaws. It may still be a fair point."
    )
