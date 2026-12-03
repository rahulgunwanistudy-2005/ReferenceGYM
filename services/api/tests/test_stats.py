import math

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st
from scipy import stats as sps

from engine.stats import (
    StatClaim,
    check_p,
    grim_consistent,
    p_value,
    percent_consistent,
    proven_inconsistent,
)


@pytest.mark.parametrize(
    ("claim", "consistent", "decision_error"),
    [
        (StatClaim("t", "28", "", "2.10", "=", ".045"), True, False),
        (StatClaim("t", "28", "", "1.20", "=", ".001"), False, True),
        (StatClaim("F", "1", "28", "4.42", "=", ".045"), True, False),
        (StatClaim("chi2", "1", "", "3.84", "=", ".050"), True, False),
        (StatClaim("r", "48", "", ".30", "=", ".034"), True, False),
        (StatClaim("z", "", "", "1.96", "=", ".050"), True, False),
        (StatClaim("t", "28", "", "2.10", "<", ".05"), True, False),
        (StatClaim("t", "28", "", "2.10", "=", ".030"), False, False),
        (StatClaim("t", "28", "", "2.10", ">", ".05"), False, True),
    ],
)
def test_known_claims(claim: StatClaim, consistent: bool, decision_error: bool) -> None:
    check = check_p(claim)
    assert (check.consistent, check.decision_error) == (consistent, decision_error)


def test_one_tailed_result_is_never_called_proven_wrong() -> None:
    claim = StatClaim("t", "28", "", "1.80", "=", ".041")  # two-tailed .083, one-tailed .041
    assert not check_p(claim).consistent
    assert not proven_inconsistent(claim)


@given(st.floats(0.01, 30), st.integers(3, 500))
def test_honestly_reported_t_is_always_consistent(t: float, df: int) -> None:
    printed_t, p = f"{t:.2f}", float(2 * sps.t.sf(t, df))
    claim = StatClaim("t", str(df), "", printed_t, "=", f"{p:.3f}")
    if p < 0.001:
        claim = StatClaim("t", str(df), "", printed_t, "<", "0.001")
    assert check_p(claim).consistent
    assert not proven_inconsistent(claim)


@given(st.floats(0.01, 60), st.integers(1, 6), st.integers(5, 300))
def test_honestly_reported_f_is_always_consistent(f: float, df1: int, df2: int) -> None:
    p = float(sps.f.sf(f, df1, df2))
    assume(p >= 0.001)
    assert check_p(StatClaim("F", str(df1), str(df2), f"{f:.2f}", "=", f"{p:.3f}")).consistent


@given(st.lists(st.integers(1, 7), min_size=5, max_size=95))
def test_grim_accepts_every_real_mean(values: list[int]) -> None:
    assert grim_consistent(f"{sum(values) / len(values):.2f}", len(values))


def test_grim_rejects_the_textbook_case() -> None:
    assert not grim_consistent("5.19", 28)
    assert grim_consistent("5.18", 28)


@given(st.integers(1, 500), st.integers(1, 500))
def test_true_percentages_are_consistent(count: int, total: int) -> None:
    assume(count <= total)
    assert percent_consistent(count, total, f"{100 * count / total:.1f}")


def test_r_is_symmetric_and_safe_at_one() -> None:
    assert math.isclose(p_value("r", 0.4, 30), p_value("r", -0.4, 30))
    assert p_value("r", 1.0, 30) >= 0
