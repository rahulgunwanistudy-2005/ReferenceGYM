"""How long grading and building take on one CPU, with the local matcher and no AI judge.

make eval
"""

import platform
import statistics
from random import Random
from time import perf_counter

from engine.builder import build
from engine.catalogue import load_doc, load_item, load_manifest
from engine.grader import Grader
from eval.report import publish
from eval.simulated_reviews import simulate


def _ms(seconds: list[float]) -> dict[str, float]:
    ordered = sorted(seconds)
    return {
        "median_ms": round(statistics.median(ordered) * 1000, 1),
        "p95_ms": round(ordered[int(0.95 * (len(ordered) - 1))] * 1000, 1),
        "max_ms": round(ordered[-1] * 1000, 1),
    }


def main() -> None:
    rng, grader = Random(3), Grader()
    entries = load_manifest()
    builds, grades = [], []
    for entry in entries:
        doc = load_doc(entry)
        start = perf_counter()
        build(doc, entry.seed)
        builds.append(perf_counter() - start)
        item = load_item(entry)
        for _ in range(5):
            comments, _ = simulate(item, rng)
            start = perf_counter()
            grader.grade(item.doc, item.flaws, comments)
            grades.append(perf_counter() - start)
    publish(
        "performance",
        {
            "what": "Wall-clock time on the development machine. Grading here is the local matcher only; "
            "a review with close calls also waits for the AI judge, which this does not measure.",
            "machine": f"{platform.machine()}, Python {platform.python_version()}",
            "grade_one_review": {"reviews": len(grades), **_ms(grades)},
            "build_one_paper": {"papers": len(builds), **_ms(builds)},
            "llm_cost_per_review_without_judge_usd": 0,
        },
    )


if __name__ == "__main__":
    main()
