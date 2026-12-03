"""Adaptive practice: an Elo rating per flaw class, and the paper that stretches it best."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from engine.builder import Flaw
from engine.grader.scoring import CREDIT
from engine.grader.types import FlawGrade

START = 1200.0
K = 48.0
TARGET = (0.60, 0.70)
CLASSES = ("statistics", "reporting", "design", "inference")


def expected(skill: float, difficulty: float) -> float:
    return 1 / (1 + 10 ** ((difficulty - skill) / 400))


def prior_difficulty(flaw: Flaw) -> float:
    """Until blind reviewers have been run: omissions and arithmetic are harder to spot."""
    return START + (150 if flaw.omission else 0) + (80 if flaw.flaw_class == "statistics" else 0)


def difficulty(flaw: Flaw, findability: float | None) -> float:
    """Blind reviewers who find it less often make it harder; the prior stands in when unknown."""
    if findability is None:
        return prior_difficulty(flaw)
    return START + 400 * (0.5 - findability)


@dataclass(frozen=True, slots=True)
class Skill:
    rating: float = START
    attempts: int = 0


def update(
    skills: Mapping[str, Skill],
    flaws: Sequence[Flaw],
    grades: Sequence[FlawGrade],
    findability: Mapping[str, float] | None = None,
) -> dict[str, Skill]:
    """Skills after one review. Abstained flaws teach us nothing and are skipped."""
    new = dict(skills)
    by_id = {f.id: f for f in flaws}
    for grade in grades:
        if grade.abstained:
            continue
        flaw = by_id[grade.flaw_id]
        skill = new.get(flaw.flaw_class, Skill())
        odds = expected(skill.rating, difficulty(flaw, (findability or {}).get(flaw.id)))
        rating = skill.rating + K * (CREDIT[grade.verdict] - odds)
        new[flaw.flaw_class] = Skill(rating, skill.attempts + 1)
    return new


@dataclass(frozen=True, slots=True)
class Choice:
    item_id: str
    expected_recall: float
    weakest: str


def _expected_recall(
    flaws: Sequence[Flaw], skills: Mapping[str, Skill], found: Mapping[str, float]
) -> float:
    weight = sum(f.severity for f in flaws)
    odds = (
        f.severity
        * expected(skills.get(f.flaw_class, Skill()).rating, difficulty(f, found.get(f.id)))
        for f in flaws
    )
    return sum(odds) / weight


def weakest(skills: Mapping[str, Skill]) -> str:
    return min(CLASSES, key=lambda c: skills.get(c, Skill()).rating)


def next_item(
    catalogue: Mapping[str, Sequence[Flaw]],
    skills: Mapping[str, Skill],
    done: set[str],
    findability: Mapping[str, Mapping[str, float]] | None = None,
) -> Choice | None:
    """The unseen paper nearest the 60–70% band, with a bonus for the weakest flaw class."""
    weak, low, high = weakest(skills), *TARGET
    best: tuple[float, str, float] | None = None
    for item_id, flaws in sorted(catalogue.items()):
        if item_id in done:
            continue
        recall = _expected_recall(flaws, skills, (findability or {}).get(item_id, {}))
        miss = max(low - recall, recall - high, 0.0)
        practice = sum(f.severity for f in flaws if f.flaw_class == weak)
        cost = miss - 0.3 * practice / sum(f.severity for f in flaws)
        if best is None or cost < best[0]:
            best = (cost, item_id, recall)
    return Choice(best[1], best[2], weak) if best else None
