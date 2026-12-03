"""Sentence splitting that survives scholarly prose ("et al.", "p < .05", "Fig. 2")."""

import re
from itertools import pairwise

_ABBREVIATIONS = frozenset(
    "al approx ca cf dr eq eqs etc e.g fig figs i.e inc jr mr mrs ms no nos pp prof ref refs resp "
    "sect sr st suppl tab vol vs viz i.v s.d s.e.m".split()
)
_BOUNDARY = re.compile(
    r"[.!?]"  # terminator
    r"(?:\s?\[[\d,;\s–-]+\]|[\d,–-]*)"  # trailing citation, bracketed or superscript
    r"[\"”’)\]]*"
    r"\s+"
    r"(?=[\"“‘(\[]?[A-Z0-9α-ωΑ-Ω])"
)
_LAST_WORD = re.compile(r"([A-Za-z][A-Za-z.]*)$")
_OPENERS, _CLOSERS = "([", ")]"


def _is_abbreviation(prefix: str) -> bool:
    """True when the text before a full stop ends in an abbreviation or an initial."""
    match = _LAST_WORD.search(prefix)
    if match is None:
        return False
    word = match.group(1)
    return word.lower() in _ABBREVIATIONS or (len(word) == 1 and word.isupper())


def _bracket_depth(text: str) -> int:
    depth = 0
    for char in text:
        if char in _OPENERS:
            depth += 1
        elif char in _CLOSERS:
            depth = max(0, depth - 1)
    return depth


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """Return contiguous (start, end) spans whose concatenation is exactly `text`."""
    starts = [0]
    for match in _BOUNDARY.finditer(text):
        segment = text[starts[-1] : match.start()]
        if _bracket_depth(segment) > 0:
            continue
        if text[match.start()] == "." and _is_abbreviation(segment):
            continue
        starts.append(match.end())
    starts.append(len(text))
    return [(a, b) for a, b in pairwise(starts) if b > a]
