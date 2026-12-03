"""Build one practice item: choose sites, mutate, then re-prove every flaw on the final paper."""

from collections import Counter
from dataclasses import asdict, dataclass
from random import Random
from typing import Any

from engine.docmodel import Doc
from engine.operators import OPERATORS, Mutation, OracleResult, Site, apply

MIN_FLAWS, MAX_FLAWS = 3, 6
MAX_PER_SECTION = 2


@dataclass(frozen=True, slots=True)
class Flaw:
    """One ledger entry. `leaf_id` + [start, end) locates it in the seeded paper.

    For a deletion the span is empty and sits at the end of the leaf before the last gap, and
    `gaps` lists every removed run of text with the leaf it used to follow.
    """

    id: str
    operator: str
    title: str
    flaw_class: str
    severity: int
    omission: bool
    leaf_id: str
    start: int
    end: int
    before: str
    after: str
    rationale: str
    coach: str
    evidence: dict[str, Any]
    slots: dict[str, Any]
    gaps: tuple[tuple[str, str], ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PracticeItem:
    id: str
    seed: int
    original: Doc
    doc: Doc
    flaws: tuple[Flaw, ...]
    rejected: int

    @property
    def minutes(self) -> int:
        """Reading time at 220 words a minute plus ten to write. It must not hint at the flaw count."""
        words = sum(len(x.text.split()) for x in self.doc.leaves if x.kind != "cell")
        return round(words / 220 + 10)


def _candidates(doc: Doc, rng: Random) -> list[tuple[str, Site]]:
    """Every applicable site, shuffled, interleaved so each operator gets a turn."""
    pools = {op_id: op.applicable(doc) for op_id, op in OPERATORS.items()}
    for sites in pools.values():
        rng.shuffle(sites)
    order = [op_id for op_id, sites in pools.items() if sites]
    # Omissions first: they are scarce and every item should have one when the paper allows it.
    order.sort(key=lambda op_id: (not OPERATORS[op_id].omission, rng.random()))
    ranked: list[tuple[str, Site]] = []
    while any(pools[op_id] for op_id in order):
        ranked += [(op_id, pools[op_id].pop()) for op_id in order if pools[op_id]]
    return ranked


def _section(doc: Doc, leaf_id: str) -> str:
    """The nearest heading above a leaf."""
    i = doc.position(leaf_id)
    return next((x.id for x in reversed(doc.leaves[: i + 1]) if x.kind == "heading"), "")


def choose_mutations(doc: Doc, rng: Random) -> tuple[list[Mutation], int]:
    """Pick non-overlapping mutations whose oracles prove them one at a time."""
    chosen: list[Mutation] = []
    sections: Counter[str] = Counter()
    operators: Counter[str] = Counter()
    used: set[str] = set()
    rejected = 0
    for op_id, site in _candidates(doc, rng):
        if len(chosen) == MAX_FLAWS:
            break
        protected = {v for k, v in site.payload.items() if k in ("support", "promised", "claim")}
        section = _section(doc, site.leaf_ids[0])
        if sections[section] >= MAX_PER_SECTION or operators[op_id] >= 2:
            continue
        mutation = OPERATORS[op_id].mutate(doc, site, rng)
        if mutation is None or used & set(mutation.leaf_ids):
            continue
        if not OPERATORS[op_id].oracle(doc, apply(doc, mutation), mutation).proven:
            rejected += 1
            continue
        chosen.append(mutation)
        used |= protected.union(mutation.leaf_ids)
        sections[section] += 1
        operators[op_id] += 1
    return chosen, rejected


def prove_all(
    original: Doc, mutations: list[Mutation]
) -> tuple[Doc, list[tuple[Mutation, OracleResult]]]:
    """Apply everything, then drop flaws that no longer prove until all that remain do."""
    while True:
        doc = original
        for mutation in mutations:
            doc = apply(doc, mutation)
        results = [(m, OPERATORS[m.operator].oracle(original, doc, m)) for m in mutations]
        survivors = [m for m, r in results if r.proven]
        if len(survivors) == len(mutations):
            return doc, results
        mutations = survivors


def _gaps(original: Doc, doc: Doc, mutation: Mutation) -> tuple[tuple[str, str], ...]:
    """(leaf before the gap, removed text) for every run of deleted sentences."""
    removed: dict[str, list[str]] = {}
    for edit in sorted(mutation.edits, key=lambda e: original.position(e.leaf_id)):
        if edit.delete:
            before = original.leaves[: original.position(edit.leaf_id)]
            anchor = next(x.id for x in reversed(before) if x.id in doc)
            removed.setdefault(anchor, []).append(original.leaf(edit.leaf_id).text)
    return tuple((anchor, " ".join(texts)) for anchor, texts in removed.items())


def _locate(
    doc: Doc, mutation: Mutation, gaps: tuple[tuple[str, str], ...]
) -> tuple[str, int, int]:
    if gaps:
        end = len(doc.leaf(gaps[-1][0]).text)
        return gaps[-1][0], end, end
    edit = mutation.edits[0]
    return edit.leaf_id, edit.start, edit.start + len(edit.text)


def _flaw(original: Doc, doc: Doc, mutation: Mutation, result: OracleResult, number: int) -> Flaw:
    op = OPERATORS[mutation.operator]
    gaps = _gaps(original, doc, mutation)
    leaf_id, start, end = _locate(doc, mutation, gaps)
    return Flaw(
        id=f"f{number}", operator=op.id, title=op.title, flaw_class=op.flaw_class,
        severity=op.severity, omission=op.omission, leaf_id=leaf_id, start=start, end=end,
        before=mutation.before, after=mutation.after, rationale=mutation.rationale,
        coach=op.coach(mutation), evidence=result.evidence, slots=mutation.slots,
        gaps=gaps,
    )  # fmt: skip


def build(doc: Doc, seed: int) -> PracticeItem | None:
    """Return a practice item, or None when too few provable flaws fit this paper."""
    rng = Random(seed)
    mutations, rejected = choose_mutations(doc, rng)
    seeded, results = prove_all(doc, mutations)
    if len(results) < MIN_FLAWS:
        return None
    results.sort(key=lambda r: max(doc.position(x) for x in r[0].leaf_ids))
    flaws = tuple(_flaw(doc, seeded, m, r, i) for i, (m, r) in enumerate(results, 1))
    return PracticeItem(doc.meta.pmcid.lower(), seed, doc, seeded, flaws, rejected)


def verify(item: PracticeItem) -> bool:
    """Rebuild from the original with the same seed and check nothing changed."""
    again = build(item.original, item.seed)
    return again is not None and again.doc == item.doc and again.flaws == item.flaws
