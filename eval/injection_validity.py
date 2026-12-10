"""Re-prove every planted flaw, and check each oracle stays silent on the untouched paper.

make eval
"""

from collections import Counter
from random import Random

from engine.builder import choose_mutations, prove_all, verify
from engine.catalogue import load_item, load_manifest
from engine.operators import OPERATORS
from eval.report import publish


def main() -> None:
    proven: Counter[str] = Counter()
    planted: Counter[str] = Counter()
    false_fires: Counter[str] = Counter()
    rebuilt = rejected = 0
    entries = load_manifest()
    for entry in entries:
        item = load_item(entry)
        rebuilt += verify(item)
        mutations, refused = choose_mutations(item.original, Random(item.seed))
        rejected += refused
        _, results = prove_all(item.original, mutations)
        for mutation, result in results:
            planted[mutation.operator] += 1
            proven[mutation.operator] += result.proven
            # The control: the same oracle, shown the paper as the authors published it.
            control = OPERATORS[mutation.operator].oracle(item.original, item.original, mutation)
            false_fires[mutation.operator] += control.proven
    publish(
        "injection_validity",
        {
            "what": "Every planted flaw re-proved by its oracle on the final seeded paper, and the same "
            "oracle run on the unchanged published paper, where it must not fire. Rebuilds use the "
            "stored seed and must reproduce each paper exactly.",
            "papers": len(entries),
            "papers_rebuilt_identically": rebuilt,
            "flaws": sum(planted.values()),
            "flaws_proven": sum(proven.values()),
            "oracle_fired_on_unchanged_paper": sum(false_fires.values()),
            "candidate_edits_rejected_by_oracles": rejected,
            "by_operator": {
                op: {"planted": planted[op], "proven": proven[op], "false_fires": false_fires[op]}
                for op in OPERATORS
            },
        },
    )


if __name__ == "__main__":
    main()
