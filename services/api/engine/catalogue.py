"""The committed corpus: JATS files plus a manifest that pins licence, hash and seed."""

import gzip
import hashlib
import json
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path

from engine.builder import PracticeItem, build
from engine.corpus import require_cc_by
from engine.docmodel import Doc, parse_jats

DATA = Path(__file__).resolve().parents[3] / "data"


class CorpusError(RuntimeError):
    """The committed corpus does not match its manifest."""


@dataclass(frozen=True, slots=True)
class Entry:
    pmcid: str
    seed: int
    field: str
    metadata_license: str
    sha256: str

    @property
    def item_id(self) -> str:
        return self.pmcid.lower()


def jats_path(pmcid: str, data: Path = DATA) -> Path:
    return data / "jats" / f"{pmcid}.xml.gz"


def load_manifest(data: Path = DATA) -> list[Entry]:
    return [Entry(**row) for row in json.loads((data / "corpus.json").read_text())]


def save_manifest(entries: list[Entry], data: Path = DATA) -> None:
    rows = [asdict(e) for e in entries]
    (data / "corpus.json").write_text(json.dumps(rows, indent=2) + "\n")


def load_doc(entry: Entry, data: Path = DATA) -> Doc:
    """Parse one paper, refusing it if the file changed or is not CC BY."""
    xml = gzip.decompress(jats_path(entry.pmcid, data).read_bytes())
    if hashlib.sha256(xml).hexdigest() != entry.sha256:
        raise CorpusError(f"{entry.pmcid}: file does not match its recorded hash")
    require_cc_by(entry.metadata_license, xml)
    return parse_jats(xml)


@cache
def load_item(entry: Entry, data: Path = DATA) -> PracticeItem:
    item = build(load_doc(entry, data), entry.seed)
    if item is None:
        raise CorpusError(f"{entry.pmcid}: seed {entry.seed} no longer yields enough flaws")
    return item
