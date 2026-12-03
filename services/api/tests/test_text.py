import pytest
from hypothesis import given
from hypothesis import strategies as st

from engine.text import sentence_spans


def split(text: str) -> list[str]:
    return [text[a:b].strip() for a, b in sentence_spans(text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("One. Two.", 2),
        ("As shown by Smith et al. (2019), it works. Next.", 2),
        ("The effect was real, t(28) = 2.10, p < .05. We then stopped.", 2),
        ("See Fig. 2 for details. It shows growth.", 2),
        ("Anxiety fell, e.g. Beck scores dropped.", 1),
        ("The trial ended (see Table 2. Values are means). It worked.", 2),
        ("Scores rose by 3.5 points. Nobody left.", 2),
        ("It was replicated.12 The second study agreed.", 2),
        ("It was replicated [4, 5]. The second study agreed.", 2),
        ("J. R. Smith ran it. She left.", 2),
        ("Was it real? It was.", 2),
    ],
)
def test_splits_scholarly_prose(text: str, expected: int) -> None:
    assert len(split(text)) == expected


@given(st.text(alphabet=st.sampled_from("ab .,()[]AB12?!\"et al"), max_size=200))
def test_spans_always_rebuild_the_text(text: str) -> None:
    assert "".join(text[a:b] for a, b in sentence_spans(text)) == text
