"""Stage 1: a small multinomial logistic model over interpretable features.

Trained offline by `eval/train_matcher.py`; only numpy is needed to run it.
"""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from engine.builder import Flaw
from engine.docmodel import Doc
from engine.grader.features import FEATURES, features
from engine.grader.types import Comment, Verdict

WEIGHTS = Path(__file__).with_name("matcher.json")
LABELS: tuple[Verdict, ...] = ("missed", "partial", "caught")


def expand(x: list[float]) -> list[float]:
    """Add the interactions a reviewer cares about: right place AND right problem."""
    anchor = max(x[0], 0.5 * x[1])
    topic, problem, values = x[2], x[3], x[4]
    return [*x, anchor * topic, anchor * problem, topic * problem, values * problem]


@dataclass(frozen=True, slots=True)
class Matcher:
    coef: NDArray[np.float64]
    intercept: NDArray[np.float64]
    sure: dict[Verdict, float]

    def probabilities(self, flaw: Flaw, comment: Comment, doc: Doc) -> NDArray[np.float64]:
        logits = self.coef @ np.array(expand(features(flaw, comment, doc))) + self.intercept
        weights = np.exp(logits - logits.max())
        return np.asarray(weights / weights.sum(), dtype=np.float64)

    def decide(self, p: NDArray[np.float64]) -> tuple[Verdict, float, bool]:
        """The likeliest verdict, how likely, and whether that clears the bar for this verdict."""
        verdict = LABELS[int(p.argmax())]
        return verdict, float(p.max()), bool(p.max() >= self.sure[verdict])

    def to_json(self) -> str:
        data = {
            "features": FEATURES, "labels": LABELS, "coef": self.coef.round(4).tolist(),
            "intercept": self.intercept.round(4).tolist(), "sure": self.sure,
        }  # fmt: skip
        return json.dumps(data, indent=1)


@cache
def load_matcher(path: Path = WEIGHTS) -> Matcher:
    data = json.loads(path.read_text())
    if tuple(data["features"]) != FEATURES:
        raise ValueError("matcher.json was trained on different features; run `make train`")
    return Matcher(np.array(data["coef"]), np.array(data["intercept"]), data["sure"])
