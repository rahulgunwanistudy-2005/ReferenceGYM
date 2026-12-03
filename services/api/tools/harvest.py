"""Add papers to the corpus: check the licence, keep the JATS, pick the most varied seed.

python -m tools.harvest "Field name" PMC123 PMC456 ...
"""

import gzip
import hashlib
import sys

from engine.builder import PracticeItem, build
from engine.catalogue import Entry, jats_path, load_manifest, save_manifest
from engine.corpus import PaperSource, require_cc_by
from engine.docmodel import Doc, parse_jats

SEEDS = range(1, 25)


def variety(item: PracticeItem) -> tuple[int, int, int]:
    kinds = {f.operator for f in item.flaws}
    return len({f.flaw_class for f in item.flaws}), len(kinds), -len(item.flaws)


def best_seed(doc: Doc) -> int | None:
    built = [item for seed in SEEDS if (item := build(doc, seed))]
    return max(built, key=variety).seed if built else None


def add(pmcid: str, field: str, license_name: str, xml: bytes) -> str:
    """Put one paper in the corpus and say what happened."""
    require_cc_by(license_name, xml)
    seed = best_seed(parse_jats(xml))
    if seed is None:
        return f"{pmcid}: too few provable flaws, skipped"
    path = jats_path(pmcid)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(xml, mtime=0))
    entry = Entry(pmcid, seed, field, license_name, hashlib.sha256(xml).hexdigest())
    save_manifest([*(e for e in load_manifest() if e.pmcid != pmcid), entry])
    return f"{pmcid}: added with seed {seed}"


def main(field: str, pmcids: list[str]) -> None:
    source = PaperSource()
    query = " OR ".join(f"PMCID:{x}" for x in pmcids)
    for record in source.search(query, len(pmcids)):
        pmcid = record["pmcid"]
        print(add(pmcid, field, record.get("license", ""), source.full_text(pmcid)), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
