"""Write the static files the website needs. Seeded papers only: the ledger stays on the server.

make export
"""

import json
from pathlib import Path
from typing import Any

from app.catalogue import item, items, listing, paper
from engine.baseline import locate
from engine.catalogue import DATA
from engine.operators import OPERATORS
from engine.render import attribution
from engine.stats import StatClaim, check_p

WEB = DATA.parent / "apps" / "web"
HERO_ITEM, HERO_OPERATOR = "pmc12857555", "ABSTRACT_RESULTS_CONTRADICTION"
CLAIMS = [
    StatClaim("t", "28", "", "2.10", "=", ".045"),
    StatClaim("t", "78", "", "-3.10", "=", ".003"),
    StatClaim("F", "1", "118", "3.50", "<", ".001"),
    StatClaim("F", "5", "384", "2.13", "<", ".001"),
    StatClaim("chi2", "6", "", "17.24", "<", ".01"),
    StatClaim("r", "48", "", ".30", "=", ".034"),
    StatClaim("z", "", "", "1.64", "=", ".033"),
]


def _write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")


def hero() -> dict[str, Any]:
    """One paragraph for the landing page, with the answers: nobody is graded on it."""
    found = item(HERO_ITEM)
    home = next(f for f in found.flaws if f.operator == HERO_OPERATOR)
    block = found.doc.leaf(home.leaf_id).block
    sentences = [x for x in found.doc.leaves if x.block == block]
    ids = {x.id for x in sentences}
    keep = ("id", "leaf_id", "start", "end", "before", "after", "title", "rationale")
    return {
        "attribution": attribution(found.doc),
        "sentences": [{"id": x.id, "text": x.text} for x in sentences],
        "flaws": [
            {k: getattr(f, k) for k in keep} for f in found.flaws
            if f.leaf_id in ids and not f.omission
        ],
    }  # fmt: skip


def sample(path: Path) -> list[dict[str, Any]]:
    doc = item(path.stem).doc
    out = []
    for c in json.loads(path.read_text()):
        leaf_ids = [x.id for x in doc.leaves if c["quote"] and c["quote"] in x.text]
        out.append({**c, "leaf_ids": leaf_ids or list(locate(doc, c["quote"]))})
    return out


def operators() -> list[dict[str, Any]]:
    used = [f.operator for i in items().values() for f in i.flaws]
    return [
        {
            "id": op.id, "title": op.title, "flaw_class": op.flaw_class, "severity": op.severity,
            "omission": op.omission, "planted": used.count(op.id),
        }
        for op in OPERATORS.values()
    ]  # fmt: skip


def main() -> None:
    _write(WEB / "data" / "catalogue.json", listing())
    _write(WEB / "data" / "operators.json", operators())
    _write(WEB / "data" / "hero.json", hero())
    _write(
        WEB / "data" / "p-values.json",
        [
            {"test": c.test, "df1": c.df1, "df2": c.df2, "statistic": c.statistic,
             "p": check_p(c).recomputed}
            for c in CLAIMS
        ],
    )  # fmt: skip
    for item_id in items():
        _write(WEB / "public" / "papers" / f"{item_id}.json", paper(item_id))
    for path in (DATA / "samples").glob("*.json"):
        _write(WEB / "public" / "samples" / path.name, sample(path))


if __name__ == "__main__":
    main()
