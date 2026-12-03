"""The published scoring formula."""

from collections import defaultdict

from engine.builder import Flaw
from engine.grader.types import ClassScore, ExtraComment, FlawGrade, Scorecard

CREDIT = {"caught": 1.0, "partial": 0.5, "missed": 0.0}
RECALL_POINTS, EXPLANATION_POINTS, FALSE_ALARM_PENALTY = 80, 20, 5
FORMULA = (
    "Score = 80 × recall + 20 × explanation − 5 per false alarm. Recall weights each flaw by "
    "severity; a full catch counts 1 and a partial catch ½. Flaws marked “needs a human look” are "
    "left out. A false alarm is an accusation shown to be wrong."
)


def _recall(pairs: list[tuple[Flaw, FlawGrade]]) -> float:
    total = sum(f.severity for f, _ in pairs)
    return sum(f.severity * CREDIT[g.verdict] for f, g in pairs) / total if total else 0.0


def score(
    flaws: tuple[Flaw, ...], grades: list[FlawGrade], extras: list[ExtraComment]
) -> Scorecard:
    by_id = {f.id: f for f in flaws}
    graded = [(by_id[g.flaw_id], g) for g in grades if not g.abstained]
    found = [(f, g) for f, g in graded if g.verdict != "missed"]
    recall = _recall(graded)
    weight = sum(f.severity for f, _ in graded)
    explanation = sum(f.severity * g.explanation / 2 for f, g in found) / weight if weight else 0.0
    false_alarms = sum(e.kind == "incorrect" for e in extras)
    accusations = len(found) + false_alarms
    groups: dict[str, list[tuple[Flaw, FlawGrade]]] = defaultdict(list)
    for flaw, grade in graded:
        groups[flaw.flaw_class].append((flaw, grade))
    raw = RECALL_POINTS * recall + EXPLANATION_POINTS * explanation
    return Scorecard(
        recall=recall,
        precision=len(found) / accusations if accusations else None,
        explanation=explanation,
        score=max(0, round(raw - FALSE_ALARM_PENALTY * false_alarms)),
        by_class=[
            ClassScore(
                name, _recall(pairs),
                sum(g.verdict == "caught" for _, g in pairs),
                sum(g.verdict == "partial" for _, g in pairs), len(pairs),
            )
            for name, pairs in sorted(groups.items())
        ],
        grades=grades,
        extras=extras,
    )  # fmt: skip
