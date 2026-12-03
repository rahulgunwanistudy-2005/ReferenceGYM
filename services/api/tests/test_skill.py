import pytest

from engine.baseline import PROMPTS, findability, locate, run
from engine.builder import build
from engine.grader import Grader
from engine.grader.types import FlawGrade
from engine.llm import LLM
from engine.llm.client import MemoryCache
from engine.skill import START, Skill, difficulty, expected, next_item, update, weakest
from tests.papers import survey, trial
from tests.test_grader import FakeProvider


def _items():  # type: ignore[no-untyped-def]
    return {"a": build(survey(), 1), "b": build(trial(), 1)}


def test_even_match_is_a_coin_flip_and_skill_helps() -> None:
    assert expected(START, START) == pytest.approx(0.5)
    assert expected(START + 200, START) > 0.7


def test_catching_raises_the_class_and_missing_lowers_it() -> None:
    item = build(survey(), 1)
    assert item is not None
    up = update({}, item.flaws, [FlawGrade(f.id, "caught") for f in item.flaws])
    down = update({}, item.flaws, [FlawGrade(f.id, "missed") for f in item.flaws])
    assert all(s.rating > START for s in up.values())
    assert all(s.rating < START for s in down.values())
    skipped = [FlawGrade(f.id, "caught", abstained=True) for f in item.flaws]
    assert update({}, item.flaws, skipped) == {}


def test_findability_replaces_the_prior() -> None:
    item = build(survey(), 1)
    assert item is not None
    flaw = item.flaws[0]
    assert difficulty(flaw, 0.0) > difficulty(flaw, 0.5) > difficulty(flaw, 1.0)
    assert difficulty(flaw, None) >= START


def test_next_skips_finished_papers() -> None:
    flaws = {k: v.flaws for k, v in _items().items()}
    first = next_item(flaws, {}, set())
    assert first is not None
    second = next_item(flaws, {}, {first.item_id})
    assert second is not None
    assert second.item_id != first.item_id
    assert next_item(flaws, {}, set(flaws)) is None


def test_weakest_class_is_the_lowest_rating() -> None:
    assert weakest({"design": Skill(900, 3)}) == "design"


def test_blind_reviewer_is_graded_like_a_student() -> None:
    item = build(survey(), 1)
    assert item is not None
    flaw = next(f for f in item.flaws if not f.omission)
    quote = item.doc.leaf(flaw.leaf_id).text
    answer = {"comments": [{"quote": quote, "comment": "This contradicts the rest of the paper."}]}
    result = run(item, LLM(FakeProvider(lambda _: answer), MemoryCache()), "plain", Grader())
    assert flaw.leaf_id in result.comments[0].leaf_ids
    shares = findability(item, [result.card])
    assert all(0 <= v <= 1 for v in shares.values())
    assert set(PROMPTS) == {"plain", "checklist"}


def test_quotes_that_are_not_in_the_paper_pin_nothing() -> None:
    assert locate(survey(), "a sentence nobody wrote in this paper") == ()
    assert locate(survey(), "short") == ()
