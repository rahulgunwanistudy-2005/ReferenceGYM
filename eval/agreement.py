"""Agreement between human markers, and between each marker and the grader.

Label reviews at /admin/label (two people, blind to the grader), then export and run:

    curl -H "X-Admin-Token: $ADMIN_TOKEN" $API/admin/labels > labels.json
    make agreement LABELS=labels.json
"""

import argparse
import json
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any

from eval.report import publish

LABELS = ("caught", "partial", "missed")


def kappa(pairs: list[tuple[str, str]]) -> float | None:
    """Cohen's kappa for two raters over the same items."""
    if not pairs:
        return None
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum(left[c] * right[c] for c in LABELS) / (n * n)
    return 1.0 if expected == 1 else round((observed - expected) / (1 - expected), 3)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", type=Path)
    rows: list[dict[str, Any]] = json.loads(parser.parse_args().labels.read_text())

    by_item: dict[tuple[str, str], dict[str, str]] = defaultdict(dict)
    grader: dict[tuple[str, str], dict[str, Any]] = {}
    for r in rows:
        key = (r["review_id"], r["flaw_id"])
        by_item[key][r["labeller"]] = r["human"]
        grader[key] = r

    people = sorted({r["labeller"] for r in rows})
    between_people = {
        f"{a} and {b}": {
            "items": len(shared := [k for k, v in by_item.items() if a in v and b in v]),
            "kappa": kappa([(by_item[k][a], by_item[k][b]) for k in shared]),
        }
        for a, b in combinations(people, 2)
    }
    with_grader = {}
    for person in people:
        mine = [k for k, v in by_item.items() if person in v]
        # An overridden verdict was set by the student, so it says nothing about the grader.
        decided = [k for k in mine if not grader[k]["abstained"] and not grader[k]["overridden"]]
        with_grader[person] = {
            "items": len(mine),
            "grader_did_not_decide": len(mine) - len(decided),
            "kappa_when_grader_decided": kappa(
                [(by_item[k][person], grader[k]["grader"]) for k in decided]
            ),
        }
    publish(
        "agreement",
        {
            "what": "Cohen's kappa between human markers labelling blind to the grader, and between "
            "each marker and the grader on the flaws the grader decided.",
            "labellers": len(people),
            "reviews": len({k[0] for k in by_item}),
            "flaw_judgements": len(by_item),
            "between_people": between_people,
            "with_grader": with_grader,
        },
    )


if __name__ == "__main__":
    main()
