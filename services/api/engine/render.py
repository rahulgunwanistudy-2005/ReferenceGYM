"""Render a document for readers: structured blocks for the web, plain text for models.

The web gets JSON and React escapes every string, so paper text can never become markup.
"""

import hashlib
import json
from itertools import groupby
from typing import Any

from engine.docmodel import Doc, Leaf

WATERMARK = "TRAINING MATERIAL — CONTAINS DELIBERATELY INSERTED ERRORS — NOT THE PUBLISHED ARTICLE"


def _leaf(leaf: Leaf) -> dict[str, Any]:
    out: dict[str, Any] = {"id": leaf.id, "text": leaf.text}
    if leaf.marks:
        out["marks"] = [list(m) for m in leaf.marks]
    if leaf.tail:
        out["tail"] = leaf.tail
    return out


def _cell(leaf: Leaf) -> dict[str, Any]:
    out = _leaf(leaf)
    if leaf.header:
        out["header"] = True
    if leaf.colspan > 1:
        out["colspan"] = leaf.colspan
    if leaf.rowspan > 1:
        out["rowspan"] = leaf.rowspan
    return out


def _block(leaves: list[Leaf]) -> dict[str, Any]:
    first = leaves[0]
    if first.kind in ("title", "heading"):
        return {"type": first.kind, "level": first.level, **_leaf(first)}
    if first.kind == "sentence":
        return {"type": "paragraph", "role": first.role, "sentences": [_leaf(x) for x in leaves]}
    cells = [x for x in leaves if x.kind == "cell"]
    rows = [[_cell(c) for c in row] for _, row in groupby(cells, key=lambda c: c.row)]
    return {"type": "table", "caption": _leaf(first), "rows": rows}


def reader_blocks(doc: Doc) -> list[dict[str, Any]]:
    return [_block(list(group)) for _, group in groupby(doc.leaves, key=lambda x: x.block)]


def attribution(doc: Doc) -> dict[str, Any]:
    """Everything CC BY asks for: credit, licence, source, and a statement of changes."""
    meta = doc.meta
    return {
        "title": meta.title, "authors": list(meta.authors), "journal": meta.journal,
        "year": meta.year, "doi": meta.doi, "license_url": meta.license_url,
        "source_url": meta.source_url,
        "changes": "Changes were made: errors were inserted or text removed for training. "
        "The authors did not make these errors and have not endorsed this version.",
    }  # fmt: skip


def content_sha(blocks: list[dict[str, Any]]) -> str:
    canonical = json.dumps(blocks, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def plain_text(doc: Doc) -> str:
    """Markdown-flavoured text for a model reviewer. No ids, no hints about edits."""
    parts = []
    for _, group in groupby(doc.leaves, key=lambda x: x.block):
        leaves = list(group)
        first = leaves[0]
        if first.kind == "title":
            parts.append(f"# {first.text}")
        elif first.kind == "heading":
            parts.append(f"{'#' * (first.level + 1)} {first.text}")
        elif first.kind == "sentence":
            parts.append("".join(x.text + x.tail for x in leaves))
        else:
            rows = groupby((x for x in leaves if x.kind == "cell"), key=lambda c: c.row)
            lines = [" | ".join(c.text for c in row) for _, row in rows]
            parts.append("\n".join([first.text, *lines]))
    return "\n\n".join(parts)
