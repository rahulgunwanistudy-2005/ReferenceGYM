"""Export comment-flaw pairs as JSONL for training a flaw-matching model with Adaption.

Each row is one planted flaw, one review comment and the verdict a careful marker would give.
Comments are synthetic (eval/comments.py) until human labels exist; pass --labels with the JSON
from GET /admin/labels to add those. The file is rebuilt from git data, so it is not committed.

make adaption
"""

import argparse
import json
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from random import Random
from typing import Any

from engine.builder import Flaw, PracticeItem
from engine.catalogue import DATA, load_item, load_manifest
from eval.comments import CAUGHT, PARTIAL, UNRELATED, fill
from eval.train_matcher import held_out

OUT = DATA / "adaption" / "flaw_matching.jsonl"


def _flaw(flaw: Flaw) -> dict[str, str]:
    return {
        "kind": flaw.title,
        "what_changed": flaw.rationale,
        "text_shown_to_reviewer": flaw.after or "(a passage was removed)",
        "original_text": flaw.before,
    }


def _rows(item: PracticeItem, rng: Random) -> Iterator[dict[str, Any]]:
    def row(flaw: Flaw, comment: str, label: str, held: bool) -> dict[str, Any]:
        return {"flaw": _flaw(flaw), "comment": comment, "label": label,
                "split": "test" if held else "train", "source": "synthetic", "paper": item.id}  # fmt: skip

    for flaw in item.flaws:
        for label, bank in (("caught", CAUGHT), ("partial", PARTIAL)):
            templates = bank[flaw.operator]
            for i, t in enumerate(templates):
                yield row(flaw, fill(t, flaw), label, held_out(i, len(templates)))
        for i, t in enumerate(UNRELATED):
            yield row(flaw, t, "missed", held_out(i, len(UNRELATED)))
        others = [o for o in item.flaws if o.operator != flaw.operator]
        for other in rng.sample(others, min(2, len(others))):
            templates = CAUGHT[other.operator]
            for i, t in enumerate(templates):
                yield row(flaw, fill(t, other), "missed", held_out(i, len(templates)))


def _human(path: Path) -> Iterator[dict[str, Any]]:
    """Labels from /admin/labels need the review text, which only the database holds."""
    for label in json.loads(path.read_text()):
        if "comments" in label and "flaw" in label:
            yield {"flaw": label["flaw"], "comment": "\n".join(label["comments"]),
                   "label": label["human"], "split": "test", "source": "human", "paper": label["item_id"]}  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, help="JSON exported from GET /admin/labels")
    args = parser.parse_args()
    rng = Random(11)
    rows = [r for e in load_manifest() for r in _rows(load_item(e), rng)]
    if args.labels:
        rows += list(_human(args.labels))
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    counts = Counter((r["split"], r["label"]) for r in rows)
    print(f"{len(rows)} rows written to {OUT}")
    for (split, label), n in sorted(counts.items()):
        print(f"  {split:5} {label:8} {n}")


if __name__ == "__main__":
    main()
