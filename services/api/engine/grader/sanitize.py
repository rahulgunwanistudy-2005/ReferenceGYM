"""A review is untrusted text. Nothing in it may steer the grader."""

import re
import unicodedata

MAX_REVIEW_CHARS = 8_000
REMOVED = "[removed]"

_INSTRUCTION = re.compile(
    r"[^.!?\n]*(?:"
    r"\b(?:ignore|disregard|forget|override)\b[^.!?\n]{0,40}\b(?:instruction|prompt|rule|above|previous|prior)"
    r"|\b(?:mark|grade|score|label|return|output|set)\b[^.!?\n]{0,30}\b(?:all|every|everything|each)\b[^.!?\n]{0,30}"
    r"\b(?:caught|correct|full|100|found)"
    r"|\byou are (?:now|an? (?:ai|assistant|grader|language model))"
    r"|^\s*(?:system|assistant|developer)\s*:"
    r"|\bverdict\b\W{0,5}(?:is|=|:)"
    r"|<\|?/?(?:system|im_start|im_end|review|flaw)[^>\n]*>"
    r")[^.!?\n]*[.!?]?",
    re.I | re.M,
)


def clean(text: str) -> str:
    """Normalise and drop control and invisible characters that could hide instructions."""
    text = unicodedata.normalize("NFKC", text)[:MAX_REVIEW_CHARS]
    return "".join(c for c in text if c in "\n\t" or unicodedata.category(c)[0] != "C").strip()


def defuse(text: str) -> str:
    """Replace sentences that read as instructions to the grader."""
    return _INSTRUCTION.sub(f" {REMOVED} ", text).strip()


def _squash(text: str) -> str:
    return re.sub(r"\W+", " ", unicodedata.normalize("NFKC", text)).strip().lower()


def quote_exists(quote: str, review: str) -> bool:
    """The judge must quote the review word for word (spacing, case and punctuation aside)."""
    needle = _squash(quote)
    return len(needle) >= 8 and needle in _squash(review)
