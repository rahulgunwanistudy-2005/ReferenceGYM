"""Interpretable features linking one review comment to one flaw."""

import re

from engine.builder import Flaw
from engine.docmodel import Doc
from engine.grader.types import Comment

FEATURES = (
    "anchor_exact", "anchor_near", "topic", "problem", "values", "overlap", "praise", "brief",
)  # fmt: skip

_TOPICS: dict[str, tuple[str, ...]] = {
    "STAT_P_MISMATCH": (
        r"p[- ]?values?|\bp\s*[=<>]", r"recomput|recalculat|comput|calculat|statcheck",
        r"test statistic|\b[tF]\s*\(|t[- ]?(?:test|value|stat)|F[- ]?(?:test|value|stat|ratio)|chi|z[- ]?(?:score|value)",
        r"degrees of freedom|\bdf\b", r"significan",
    ),
    "GRIM_IMPOSSIBLE_MEAN": (
        r"\bmeans?\b|\bM\s*=|average", r"impossible|grim|cannot|can't|not possible",
        r"whole|integer|granular", r"\bn\s*=|sample size|divid|multipl",
    ),
    "N_MISMATCH": (
        r"sample size|\bn\b|number of|how many", r"abstract", r"method|result|body|table|text|elsewhere|later",
        r"participants|patients|students|respondents|subjects|people|adults",
    ),
    "PERCENT_COUNT_MISMATCH": (
        r"percent|%|proportion", r"count|number|\bn\b|total|out of|denominator",
        r"add up|divid|arithmetic|calculat|sum\b|equals?",
    ),
    "OMIT_RANDOMIZATION": (
        r"randomi[sz]|random", r"allocat|assign|sequence|conceal", r"blind|mask",
    ),
    "OMIT_SAMPLE_SIZE": (
        r"sample[- ]size|number of participants|how many", r"power|g\*?power", r"justif|calculat|rationale|a priori|determin",
    ),
    "OMIT_CAUSAL_CAVEAT": (
        r"limitation|caveat|acknowledg", r"cross[- ]sectional|design", r"caus|direction|temporal",
    ),
    "SELECTIVE_OUTCOME": (
        r"outcome|endpoint|measure", r"not report|never report|unreported|missing|absent|selective|omit|no results?",
        r"method|promis|pre-?specif|listed|planned",
    ),
    "CAUSAL_OVERCLAIM": (
        r"caus", r"cross[- ]sectional|correlation|observational|design", r"overclaim|overstat|associat|infer|conclu",
    ),
    "ABSTRACT_RESULTS_CONTRADICTION": (
        r"abstract", r"results?|body|text|discussion|table", r"direction|opposite|revers|contradict|negativ|positiv|higher|lower|increas|decreas",
    ),
}  # fmt: skip
_TOPIC_PATTERNS = {op: [re.compile(p, re.I) for p in ps] for op, ps in _TOPICS.items()}
_PROBLEM = re.compile(
    r"inconsisten|mismatch|contradict|disagree|does ?n[o']t match|do(?:es)? not|did not|doesn't|don't|didn't|"
    r"wrong|incorrect|error|impossible|cannot|can't|should be|missing|absent|omit|never|no (?:mention|"
    r"description|information|detail|justif|limitation|result|sample|power)|not (?:report|describ|explain|"
    r"justif|stated|mention|clear|support|possible|given|shown|acknowledg)|lack|fail|unsupported|overstat|"
    r"overclaim|differ|opposite|revers|without|unclear how|where (?:is|are)|nowhere|what happened|omits?",
    re.I,
)
_PRAISE = re.compile(
    r"\b(?:clear(?:ly)? (?:written|described|reported)|well[- ](?:written|designed|described|reported)|"
    r"appropriate|strength|impressive|excellent|good job|i (?:like|appreciate)|nicely|solid|sound)\b",
    re.I,
)
_ABSENCE = re.compile(
    r"\bno\b|\bnot\b|n't\b|never|nowhere|missing|absent|absence|omit|omission|lack|fail|without|"
    r"\bwhy\b|\bhow (?:was|were)\b|should (?:acknowledge|mention|state|report|say|describe|explain)",
    re.I,
)
QUOTED_RUN = 6
_NUMBER = re.compile(r"(?<![\d.])\d*\.?\d+")
_WORD = re.compile(r"[a-z][a-z-]{3,}")
_COMMON = frozenset(
    "this that with from have been were which their they there these those than then when what "
    "where would could should about into also only more most some such paper study authors".split()
)


def _words(text: str) -> set[str]:
    return {w[:6] for w in _WORD.findall(text.lower()) if w not in _COMMON}


def _normal(number: str) -> str:
    return number.lstrip("0").rstrip("0").rstrip(".") if "." in number else number


def _numbers(text: str) -> set[str]:
    return {_normal(n) for n in _NUMBER.findall(text.replace(",", ""))}


def key_values(flaw: Flaw) -> set[str]:
    """Numbers that only someone looking at this flaw would cite."""
    keys = (
        "statistic",
        "recomputed",
        "mean",
        "product",
        "after_n",
        "before_n",
        "printed",
        "actual",
    )
    text = " ".join(str(flaw.slots[k]) for k in keys if k in flaw.slots)
    return {n for n in _numbers(text) if len(n) > 1}


def named_outcome(flaw: Flaw) -> str:
    return str(flaw.slots.get("outcome") or flaw.slots.get("phrase") or "").lower()


def topic_hits(operator: str, text: str) -> int:
    return sum(bool(p.search(text)) for p in _TOPIC_PATTERNS[operator])


def _near(flaw: Flaw, comment: Comment, doc: Doc) -> bool:
    """Same paragraph, or for an omission anywhere in the same part of the paper."""
    homes = [doc.leaf(x) for x in ([a for a, _ in flaw.gaps] or [flaw.leaf_id])]
    blocks, roles = {h.block for h in homes}, {h.role for h in homes if flaw.omission}
    pinned = [doc.leaf(x) for x in comment.leaf_ids if x in doc]
    return any(x.block in blocks or x.role in roles for x in pinned)


def _quoted(flaw: Flaw, text: str, doc: Doc) -> bool:
    """The comment repeats a run of words from the flawed sentence too long to be a stock phrase."""
    if flaw.omission:
        return False
    words = re.findall(r"\w+", doc.leaf(flaw.leaf_id).text.lower())
    body = " ".join(re.findall(r"\w+", text.lower()))
    runs = range(len(words) - QUOTED_RUN + 1)
    return any(" ".join(words[i : i + QUOTED_RUN]) in body for i in runs)


def _cited(flaw: Flaw, text: str) -> float:
    """Share of the flaw's own numbers, or its named outcome, that the comment mentions."""
    values, outcome = key_values(flaw), named_outcome(flaw)
    if outcome and outcome in text.lower():
        return 1.0
    return len(values & _numbers(text)) / len(values) if values else 0.0


def _exact(flaw: Flaw, comment: Comment, doc: Doc) -> bool:
    text = f"{comment.text} {comment.quote}"
    return flaw.leaf_id in comment.leaf_ids or _quoted(flaw, text, doc)


def grounded(flaw: Flaw, comment: Comment, doc: Doc) -> bool:
    """Whether a comment that sounds like a catch is tied to this flaw and not just to its topic.

    For something left out, it has to say that something is absent. For anything else, a comment
    that points at a passage has to point near the flaw or cite the flaw's own numbers.
    """
    if flaw.omission:
        return bool(_ABSENCE.search(comment.text))
    if not (comment.leaf_ids or comment.quote):
        return True
    return _cited(flaw, comment.text) > 0 or _exact(flaw, comment, doc) or _near(flaw, comment, doc)


def features(flaw: Flaw, comment: Comment, doc: Doc) -> list[float]:
    exact, cited = _exact(flaw, comment, doc), _cited(flaw, comment.text)
    context = _words(f"{flaw.before} {flaw.after}")
    spoken = _words(comment.text)
    return [
        float(exact),
        float(not exact and _near(flaw, comment, doc)),
        topic_hits(flaw.operator, comment.text) / len(_TOPIC_PATTERNS[flaw.operator]),
        float(bool(_PROBLEM.search(comment.text))),
        min(1.0, cited * 1.5),
        len(spoken & context) / len(spoken) if spoken else 0.0,
        float(bool(_PRAISE.search(comment.text))),
        float(len(comment.text.split()) < 5),
    ]
