"""The contract every flaw operator fulfils: find a site, mutate it, prove it wrong."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from random import Random
from typing import Any, ClassVar, Literal

from engine.docmodel import Doc

FlawClass = Literal["statistics", "reporting", "design", "inference"]
Severity = Literal[1, 2, 3]


@dataclass(frozen=True, slots=True)
class Edit:
    """Replace text[start:end] of one leaf. `delete` removes the whole leaf instead."""

    leaf_id: str
    start: int = 0
    end: int = 0
    text: str = ""
    delete: bool = False


@dataclass(frozen=True, slots=True)
class Site:
    """A place an operator can act on. `payload` is whatever the operator needs to mutate it."""

    leaf_ids: tuple[str, ...]
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Mutation:
    operator: str
    edits: tuple[Edit, ...]
    before: str
    after: str
    rationale: str
    slots: dict[str, Any]

    @property
    def leaf_ids(self) -> tuple[str, ...]:
        return tuple(e.leaf_id for e in self.edits)


@dataclass(frozen=True, slots=True)
class OracleResult:
    proven: bool
    evidence: dict[str, Any]


def apply(doc: Doc, mutation: Mutation) -> Doc:
    for edit in mutation.edits:
        if edit.delete:
            doc = doc.without([edit.leaf_id])
        else:
            doc = doc.map_leaf(edit.leaf_id, lambda x, e=edit: x.splice(e.start, e.end, e.text))  # type: ignore[misc]
    return doc


class Operator(ABC):
    id: ClassVar[str]
    title: ClassVar[str]
    flaw_class: ClassVar[FlawClass]
    severity: ClassVar[Severity]
    omission: ClassVar[bool] = False
    coach_template: ClassVar[str]

    @abstractmethod
    def applicable(self, doc: Doc) -> list[Site]: ...

    @abstractmethod
    def mutate(self, doc: Doc, site: Site, rng: Random) -> Mutation | None: ...

    @abstractmethod
    def oracle(self, original: Doc, mutated: Doc, mutation: Mutation) -> OracleResult: ...

    def coach(self, mutation: Mutation) -> str:
        return self.coach_template.format(**mutation.slots)

    def _mutation(
        self, edits: tuple[Edit, ...], before: str, after: str, rationale: str, **slots: Any
    ) -> Mutation:
        return Mutation(self.id, edits, before, after, rationale, slots)

    def _rewrite(
        self, doc: Doc, leaf_id: str, span: tuple[int, int], text: str, rationale: str, **slots: Any
    ) -> Mutation:
        """A single in-place edit; before/after are the full sentence for context."""
        leaf = doc.leaf(leaf_id)
        edit = Edit(leaf_id, *span, text)
        after = replace(leaf).splice(*span, text).text
        return self._mutation((edit,), leaf.text, after, rationale, **slots)
