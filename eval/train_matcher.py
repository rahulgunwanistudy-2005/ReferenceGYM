"""Fit stage 1 of the grader and write its weights to engine/grader/matcher.json.

make train
"""

from collections import Counter
from dataclasses import dataclass
from random import Random

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict

from engine.builder import Flaw, PracticeItem
from engine.catalogue import load_item, load_manifest
from engine.docmodel import Doc
from engine.grader.features import features
from engine.grader.matcher import LABELS, WEIGHTS, Matcher, expand
from engine.grader.types import Comment, Verdict
from eval.comments import CAUGHT, PARTIAL, UNRELATED, fill
from eval.report import publish

TEST_SHARE = 0.3
TARGET_PRECISION = 0.95


@dataclass(frozen=True, slots=True)
class Example:
    x: list[float]
    label: Verdict
    held_out: bool


def held_out(index: int, total: int) -> bool:
    """The last 30% of each phrasing list is never trained on."""
    return index >= round(total * (1 - TEST_SHARE))


def pin(flaw: Flaw, doc: Doc, rng: Random) -> tuple[str, ...]:
    """Students pin the sentence, a neighbour in the paragraph, or nothing at all."""
    roll = rng.random()
    if roll < 0.5:
        return (flaw.leaf_id,)
    if roll < 0.75:
        block = [x.id for x in doc.leaves if x.block == doc.leaf(flaw.leaf_id).block]
        return (rng.choice(block),)
    return ()


def stray_pin(doc: Doc, rng: Random) -> tuple[str, ...]:
    return (rng.choice([x.id for x in doc.leaves if x.kind == "sentence"]),)


def _comment(text: str, pins: tuple[str, ...]) -> Comment:
    return Comment("c", text, pins)


def examples(item: PracticeItem, rng: Random) -> list[Example]:
    out: list[Example] = []

    def add(flaw: Flaw, text: str, pins: tuple[str, ...], label: Verdict, held: bool) -> None:
        comment = _comment(text, pins)
        out.append(Example(expand(features(flaw, comment, item.doc)), label, held))

    for flaw in item.flaws:
        for i, t in enumerate(CAUGHT[flaw.operator]):
            held = held_out(i, len(CAUGHT[flaw.operator]))
            add(flaw, fill(t, flaw), pin(flaw, item.doc, rng), "caught", held)
        for i, t in enumerate(PARTIAL[flaw.operator]):
            held = held_out(i, len(PARTIAL[flaw.operator]))
            add(flaw, fill(t, flaw), (flaw.leaf_id,), "partial", held)
        for i, t in enumerate(UNRELATED):
            pins = rng.choice([(flaw.leaf_id,), stray_pin(item.doc, rng), ()])
            add(flaw, t, pins, "missed", held_out(i, len(UNRELATED)))
        for other in item.flaws:
            if other.operator == flaw.operator:
                continue
            for i, t in enumerate(CAUGHT[other.operator]):
                held = held_out(i, len(CAUGHT[other.operator]))
                add(flaw, fill(t, other), pin(other, item.doc, rng), "missed", held)
    return out


def _arrays(rows: list[Example]) -> tuple[np.ndarray, np.ndarray]:
    return np.array([r.x for r in rows]), np.array([LABELS.index(r.label) for r in rows])


def choose_bars(p: np.ndarray, y: np.ndarray) -> dict[Verdict, float]:
    """For each verdict, the lowest confidence at which it is right often enough."""
    confidence, guess = p.max(axis=1), p.argmax(axis=1)
    bars: dict[Verdict, float] = {}
    for k, label in enumerate(LABELS):
        levels = np.arange(0.4, 0.99, 0.01)
        picked = [(guess == k) & (confidence >= t) for t in levels]
        good = [
            t
            for t, m in zip(levels, picked, strict=True)
            if m.any() and (y[m] == k).mean() >= TARGET_PRECISION
        ]
        bars[label] = round(float(min(good, default=0.98)), 2)
    return bars


def main() -> None:
    rng = Random(0)
    rows = [e for entry in load_manifest() for e in examples(load_item(entry), rng)]
    train, test = [r for r in rows if not r.held_out], [r for r in rows if r.held_out]
    x, y = _arrays(train)
    model = LogisticRegression(C=2.0, max_iter=4000, class_weight="balanced").fit(x, y)
    bars = choose_bars(cross_val_predict(model, x, y, cv=5, method="predict_proba"), y)
    WEIGHTS.write_text(Matcher(model.coef_, model.intercept_, bars).to_json() + "\n")

    tx, ty = _arrays(test)
    p = model.predict_proba(tx)
    guess = p.argmax(axis=1)
    is_sure = p.max(axis=1) >= np.array([bars[LABELS[g]] for g in guess])
    table = {
        label: {
            "n": int((ty == k).sum()),
            "recall": round(float((guess[ty == k] == k).mean()), 3),
            "precision": round(float((ty[guess == k] == k).mean()), 3),
        }
        for k, label in enumerate(LABELS)
    }
    publish(
        "matcher",
        {
            "what": "Stage 1 matcher on held-out phrasings. Comments are synthetic (written for this "
            "project), so this measures wording transfer, not agreement with human graders.",
            "train_pairs": len(train), "test_pairs": len(test),
            "test_labels": dict(Counter(r.label for r in test)),
            "by_label": table,
            "confidence_bars": bars,
            "share_decided_without_llm": round(float(is_sure.mean()), 3),
            "accuracy_when_sure": round(float((guess[is_sure] == ty[is_sure]).mean()), 3),
            "accuracy_all": round(float((guess == ty).mean()), 3),
        },
    )  # fmt: skip


if __name__ == "__main__":
    main()
