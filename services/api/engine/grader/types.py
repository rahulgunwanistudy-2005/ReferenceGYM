from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Verdict = Literal["caught", "partial", "missed"]
Method = Literal["matcher", "judge", "none", "human"]
ExtraKind = Literal["valid_extra", "incorrect", "style_only", "unassessed"]


@dataclass(frozen=True, slots=True)
class Comment:
    """One point in a review, optionally pinned to passages of the paper."""

    id: str
    text: str
    leaf_ids: tuple[str, ...] = ()
    quote: str = ""


@dataclass(frozen=True, slots=True)
class FlawGrade:
    flaw_id: str
    verdict: Verdict
    quote: str = ""
    comment_id: str = ""
    explanation: int = 0
    reasoning: str = ""
    method: Method = "none"
    confidence: float = 1.0
    abstained: bool = False


@dataclass(frozen=True, slots=True)
class ExtraComment:
    comment_id: str
    kind: ExtraKind
    reason: str


@dataclass(frozen=True, slots=True)
class ClassScore:
    flaw_class: str
    recall: float
    caught: int
    partial: int
    total: int


@dataclass(frozen=True, slots=True)
class Scorecard:
    recall: float
    precision: float | None
    explanation: float
    score: int
    by_class: list[ClassScore]
    grades: list[FlawGrade]
    extras: list[ExtraComment]
    stats: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
