from hypothesis import given, settings
from hypothesis import strategies as st

from engine.builder import MAX_FLAWS, MAX_PER_SECTION, MIN_FLAWS, build, verify
from engine.docmodel import Doc
from engine.operators import OPERATORS
from engine.render import WATERMARK, attribution, content_sha, plain_text, reader_blocks
from tests.papers import survey, trial


@settings(max_examples=40, deadline=None)
@given(seed=st.integers(0, 10_000))
def test_items_are_reproducible_and_every_flaw_can_be_located(seed: int) -> None:
    item = build(survey(), seed)
    assert item is not None
    assert MIN_FLAWS <= len(item.flaws) <= MAX_FLAWS
    assert verify(item)
    for flaw in item.flaws:
        leaf = item.doc.leaf(flaw.leaf_id)
        assert 0 <= flaw.start <= flaw.end <= len(leaf.text)
        assert flaw.evidence
        if flaw.omission:
            assert flaw.start == flaw.end
            assert flaw.gaps[-1][0] == flaw.leaf_id
            assert all(a in item.doc and t not in item.doc.text() for a, t in flaw.gaps)
        else:
            assert flaw.after == leaf.text != flaw.before


@settings(max_examples=25, deadline=None)
@given(seed=st.integers(0, 10_000))
def test_flaws_do_not_pile_up(seed: int) -> None:
    item = build(survey(), seed)
    assert item is not None
    operators = [f.operator for f in item.flaws]
    assert max(operators.count(x) for x in operators) <= MAX_PER_SECTION
    assert set(operators) <= set(OPERATORS)


def test_a_paper_without_enough_sites_is_refused() -> None:
    doc = trial()
    bare = Doc(doc.meta, tuple(x for x in doc.leaves if x.role == "introduction"))
    assert build(bare, 1) is None


def test_rendering_keeps_the_text_and_hides_the_edits() -> None:
    item = build(trial(), 3)
    assert item is not None
    blocks = reader_blocks(item.doc)
    assert {b["type"] for b in blocks} >= {"title", "heading", "paragraph"}
    assert content_sha(blocks) == content_sha(reader_blocks(item.doc))
    assert content_sha(blocks) != content_sha(reader_blocks(item.original))
    text = plain_text(item.doc)
    assert text.startswith("# Music and memory")
    assert all(f.after in text for f in item.flaws)
    assert "f1" not in text


def test_attribution_states_the_licence_and_the_changes() -> None:
    credit = attribution(trial())
    assert credit["license_url"].endswith("/by/4.0/")
    assert credit["authors"] == ["Sam Doe"]
    assert "Changes were made" in credit["changes"]
    assert "DELIBERATELY INSERTED ERRORS" in WATERMARK
