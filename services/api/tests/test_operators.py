from collections.abc import Iterator
from random import Random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from engine.docmodel import Doc
from engine.operators import OPERATORS, Mutation, Operator, apply
from engine.operators.deletion import deletion
from tests.papers import survey, trial

PAPERS = {"survey": survey(), "trial": trial()}


def mutations(op: Operator, rng: Random) -> Iterator[tuple[Doc, Mutation]]:
    for doc in PAPERS.values():
        for site in op.applicable(doc):
            mutation = op.mutate(doc, site, rng)
            if mutation is not None:
                yield doc, mutation


@pytest.mark.parametrize("op", OPERATORS.values(), ids=OPERATORS.keys())
def test_every_operator_has_a_site_in_the_fixtures(op: Operator) -> None:
    assert list(mutations(op, Random(0)))


@pytest.mark.parametrize("op", OPERATORS.values(), ids=OPERATORS.keys())
@settings(max_examples=40, deadline=None)
@given(seed=st.integers(0, 2**32))
def test_mutations_are_proven_wrong_and_the_originals_are_not(op: Operator, seed: int) -> None:
    for doc, mutation in mutations(op, Random(seed)):
        mutated = apply(doc, mutation)
        assert op.oracle(doc, mutated, mutation).proven
        assert not op.oracle(doc, doc, mutation).proven


@pytest.mark.parametrize("op", OPERATORS.values(), ids=OPERATORS.keys())
@settings(max_examples=20, deadline=None)
@given(seed=st.integers(0, 2**32))
def test_mutations_touch_only_the_leaves_they_name(op: Operator, seed: int) -> None:
    for doc, mutation in mutations(op, Random(seed)):
        mutated = apply(doc, mutation)
        untouched = [x for x in doc.leaves if x.id not in mutation.leaf_ids]
        assert [x for x in mutated.leaves if x.id not in mutation.leaf_ids] == untouched


@pytest.mark.parametrize("op", OPERATORS.values(), ids=OPERATORS.keys())
def test_mutations_are_deterministic_and_coached(op: Operator) -> None:
    first = list(mutations(op, Random(7)))
    assert first == list(mutations(op, Random(7)))
    for _, mutation in first:
        assert "{" not in op.coach(mutation)
        assert op.omission == (mutation.after == "")


def _sentence(doc: Doc, start: str) -> str:
    return next(x.id for x in doc.leaves if x.text.startswith(start))


def test_deletion_refuses_to_empty_a_paragraph_or_leave_a_dangling_reference() -> None:
    doc = survey()
    block = [
        x.id for x in doc.leaves if x.block == doc.leaf(_sentence(doc, "The result held")).block
    ]
    assert deletion(doc, tuple(block)) is None
    target = _sentence(doc, "We collected data")
    pointing = doc.map_leaf(
        _sentence(doc, "The cross-sectional design"), lambda x: x.splice(0, 3, "This")
    )
    assert deletion(pointing, (target,)) is None
    assert deletion(doc, (target,)) is not None


def test_deletion_renumbers_the_ordinals_that_follow() -> None:
    doc = survey()
    for start, ordinal in (("We collected", "First, "), ("The cross-sectional", "Second, ")):
        doc = doc.map_leaf(_sentence(doc, start), lambda x, o=ordinal: x.splice(0, 0, o))
    edits = deletion(doc, (_sentence(doc, "First"),))
    assert edits is not None
    assert [e.text for e in edits if not e.delete] == ["First"]
