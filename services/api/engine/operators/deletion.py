"""Deleting sentences without leaving a trace: no dangling references, no skipped ordinals."""

import re

from engine.docmodel import Doc, Leaf
from engine.operators.base import Edit

_BACK_REFERENCE = re.compile(
    r"^(this|these|those|they|it|he|she|such|however|moreover|furthermore|in addition|additionally|"
    r"similarly|likewise|also|both|the (?:latter|former|same)|then|thus|therefore|as a result|"
    r"consequently|again|neither|conversely|in contrast|blocks?\b|randomi[sz]ation|allocation)\b",
    re.I,
)
_ORDINALS = ("First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh")
_ORDINAL = re.compile(rf"^({'|'.join(_ORDINALS)})(?=ly,|,|\s)")


def _whole(leaf: Leaf) -> bool:
    """A real sentence, not a fragment left by an abbreviation the splitter misread."""
    return bool(re.match(r"[A-Z]", leaf.text)) and leaf.text.rstrip()[-1:] in ".!?])”"


def _removable(doc: Doc, gone: set[str]) -> bool:
    """False when a paragraph would empty out or the next sentence points back at the gap."""
    for leaf_id in gone:
        siblings = [x for x in doc.leaves if x.block == doc.leaf(leaf_id).block]
        if all(x.id in gone for x in siblings):
            return False
        here = siblings.index(doc.leaf(leaf_id))
        following = next((x for x in siblings[here + 1 :] if x.id not in gone), None)
        if following is not None and _BACK_REFERENCE.match(following.text):
            return False
        around = (*siblings[max(0, here - 1) : here + 1], *([following] if following else []))
        if not all(_whole(x) for x in around):
            return False
    return True


def _section_leaves(doc: Doc, leaf_id: str) -> list[Leaf]:
    """Sentences from this leaf to the next heading."""
    out = []
    for leaf in doc.leaves[doc.position(leaf_id) :]:
        if leaf.kind == "heading":
            break
        out.append(leaf)
    return out


def _renumber(doc: Doc, gone: set[str]) -> list[Edit]:
    """After deleting "First, ...", turn the section's "Second, ..." into "First, ..." and so on."""
    edits: dict[str, Edit] = {}
    for leaf_id in sorted(gone, key=doc.position):
        match = _ORDINAL.match(doc.leaf(leaf_id).text)
        if match is None:
            continue
        rank = _ORDINALS.index(match[1])
        for leaf in _section_leaves(doc, leaf_id)[1:]:
            later = _ORDINAL.match(leaf.text)
            if later and leaf.id not in gone and _ORDINALS.index(later[1]) == rank + 1:
                edits[leaf.id] = Edit(leaf.id, *later.span(1), _ORDINALS[rank])
                rank += 1
    return list(edits.values())


def deletion(doc: Doc, leaf_ids: tuple[str, ...]) -> tuple[Edit, ...] | None:
    """Edits that remove these sentences cleanly, or None when that is not possible."""
    gone = set(leaf_ids)
    if not _removable(doc, gone):
        return None
    return (*(Edit(x, delete=True) for x in leaf_ids), *_renumber(doc, gone))
