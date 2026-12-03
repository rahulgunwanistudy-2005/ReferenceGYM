"""Grade whole simulated reviews with the local matcher alone, using held-out phrasings only.

make eval
"""

from collections import Counter
from dataclasses import replace
from random import Random

from engine.builder import PracticeItem
from engine.catalogue import load_item, load_manifest
from engine.grader import Comment, Grader
from engine.grader.types import Verdict
from eval.comments import CAUGHT, PARTIAL, UNRELATED, fill
from eval.report import publish
from eval.train_matcher import held_out, pin, stray_pin

REVIEWS_PER_PAPER = 12


def _unseen(templates: list[str]) -> list[str]:
    return [t for i, t in enumerate(templates) if held_out(i, len(templates))]


def simulate(item: PracticeItem, rng: Random) -> tuple[list[Comment], dict[str, Verdict]]:
    """A review that catches some flaws, half-catches some, and adds unrelated remarks."""
    comments: list[Comment] = []
    truth: dict[str, Verdict] = {}
    for flaw in item.flaws:
        verdict: Verdict = rng.choices(("caught", "partial", "missed"), (0.4, 0.15, 0.45))[0]
        truth[flaw.id] = verdict
        if verdict == "caught":
            text = fill(rng.choice(_unseen(CAUGHT[flaw.operator])), flaw)
            comments.append(Comment("", text, pin(flaw, item.doc, rng)))
        elif verdict == "partial":
            text = fill(rng.choice(_unseen(PARTIAL[flaw.operator])), flaw)
            comments.append(Comment("", text, (flaw.leaf_id,)))
    for text in rng.sample(_unseen(UNRELATED), 2):
        comments.append(Comment("", text, stray_pin(item.doc, rng)))
    rng.shuffle(comments)
    return [replace(c, id=f"c{i}") for i, c in enumerate(comments, 1)], truth


def main() -> None:
    rng, grader = Random(1), Grader()
    pairs: Counter[tuple[str, str]] = Counter()
    for entry in load_manifest():
        item = load_item(entry)
        for _ in range(REVIEWS_PER_PAPER):
            comments, truth = simulate(item, rng)
            for g in grader.grade(item.doc, item.flaws, comments).grades:
                pairs[truth[g.flaw_id], "abstained" if g.abstained else g.verdict] += 1
    total = sum(pairs.values())
    decided = {k: n for k, n in pairs.items() if k[1] != "abstained"}
    right = sum(n for (t, g), n in decided.items() if t == g)
    publish(
        "simulated_reviews",
        {
            "what": "Whole simulated reviews graded by the local matcher alone, with no AI judge. "
            "Wordings were held out of training. Comments are synthetic.",
            "reviews": REVIEWS_PER_PAPER * len(load_manifest()),
            "flaw_verdicts": total,
            "decided_without_llm": round(sum(decided.values()) / total, 3),
            "accuracy_when_decided": round(right / sum(decided.values()), 3),
            "missed_flaws_credited_as_caught": pairs["missed", "caught"],
            "caught_flaws_graded_missed": pairs["caught", "missed"],
            "counts_truth_then_grade": {f"{t} → {g}": n for (t, g), n in sorted(pairs.items())},
        },
    )


if __name__ == "__main__":
    main()
