"""The practice items this server offers, rebuilt from git data when it starts."""

import json
from functools import lru_cache
from typing import Any

from engine.builder import PracticeItem
from engine.catalogue import DATA, load_item, load_manifest
from engine.render import WATERMARK, attribution, content_sha, reader_blocks


class UnknownItem(KeyError):
    pass


@lru_cache
def items() -> dict[str, PracticeItem]:
    return {e.item_id: load_item(e) for e in load_manifest()}


def item(item_id: str) -> PracticeItem:
    try:
        return items()[item_id]
    except KeyError:
        raise UnknownItem(item_id) from None


@lru_cache
def listing() -> list[dict[str, Any]]:
    """What a student may know before reviewing. Never the number or kind of flaws."""
    fields = {e.item_id: e.field for e in load_manifest()}
    return [
        {
            "id": i.id, "title": i.doc.meta.title, "journal": i.doc.meta.journal,
            "year": i.doc.meta.year, "field": fields[i.id], "minutes": i.minutes,
        }
        for i in items().values()
    ]  # fmt: skip


@lru_cache
def paper(item_id: str) -> dict[str, Any]:
    found = item(item_id)
    blocks = reader_blocks(found.doc)
    summary = next(x for x in listing() if x["id"] == item_id)
    return {
        **summary, "watermark": WATERMARK, "attribution": attribution(found.doc),
        "content_sha": content_sha(blocks), "blocks": blocks,
    }  # fmt: skip


def ledger(item_id: str) -> list[dict[str, Any]]:
    return [f.to_dict() for f in item(item_id).flaws]


@lru_cache
def baseline() -> dict[str, Any]:
    """Saved AI reviewer runs. Empty until `make baseline` has been run with a model key."""
    path = DATA / "baseline.json"
    empty: dict[str, Any] = {"items": {}}
    return json.loads(path.read_text()) if path.exists() else empty


def findability(item_id: str) -> dict[str, float]:
    found: dict[str, float] = baseline()["items"].get(item_id, {}).get("findability", {})
    return found
