"""Recomputation primitives: p-values from test statistics, GRIM, and percentages.

Every comparison is done on intervals, so a reported value is only ever called wrong when no
unrounded value consistent with the rounding could have produced it.
"""

import math
from dataclasses import dataclass
from typing import Literal

from scipy import stats as sps

Test = Literal["t", "F", "chi2", "r", "z"]
Comparator = Literal["=", "<", ">"]
Interval = tuple[float, float]

ALPHA = 0.05
_EPS = 1e-12


def decimals(number: str) -> int:
    return len(number.partition(".")[2])


def rounding_interval(number: str) -> Interval:
    half = 0.5 * 10 ** -decimals(number)
    value = float(number)
    return value - half, value + half


def p_value(test: Test, statistic: float, df1: float = 0, df2: float = 0) -> float:
    """Two-tailed p for t, r and z; upper-tail p for F and chi-square."""
    if test == "t":
        return float(2 * sps.t.sf(abs(statistic), df1))
    if test == "z":
        return float(2 * sps.norm.sf(abs(statistic)))
    if test == "F":
        return float(sps.f.sf(statistic, df1, df2))
    if test == "chi2":
        return float(sps.chi2.sf(statistic, df1))
    r = min(abs(statistic), 1 - 1e-9)
    return float(2 * sps.t.sf(r * math.sqrt(df1 / (1 - r * r)), df1))


@dataclass(frozen=True, slots=True)
class StatClaim:
    """A statistic exactly as printed; numbers stay strings so precision is preserved."""

    test: Test
    df1: str
    df2: str
    statistic: str
    comparator: Comparator
    p: str


@dataclass(frozen=True, slots=True)
class PCheck:
    recomputed: float
    low: float
    high: float
    consistent: bool
    decision_error: bool

    @property
    def significant(self) -> bool:
        return self.high < ALPHA


def check_p(claim: StatClaim, *, one_tailed: bool = False) -> PCheck:
    """Compare the printed p with every p the rounded statistic allows."""
    df1, df2 = float(claim.df1 or 0), float(claim.df2 or 0)
    low_stat, high_stat = rounding_interval(claim.statistic)
    magnitude = sorted((abs(low_stat), abs(high_stat)))
    if low_stat <= 0 <= high_stat:
        magnitude[0] = 0.0
    tails = 0.5 if one_tailed and claim.test in ("t", "r", "z") else 1.0
    point, high, low = (
        tails * p_value(claim.test, s, df1, df2)
        for s in (abs(float(claim.statistic)), magnitude[0], magnitude[1])
    )
    p_low, p_high = _reported_interval(claim)
    consistent = low <= p_high + _EPS and high >= p_low - _EPS
    if claim.comparator == "<":
        consistent = low < float(claim.p) + _EPS
    elif claim.comparator == ">":
        consistent = high > float(claim.p) - _EPS
    return PCheck(point, low, high, consistent, _decision_differs(p_low, p_high, low, high))


def _reported_interval(claim: StatClaim) -> Interval:
    value = float(claim.p)
    if claim.comparator == "<":
        return 0.0, value
    if claim.comparator == ">":
        return value, 1.0
    low, high = rounding_interval(claim.p)
    return max(0.0, low), min(1.0, high)


def _decision_differs(p_low: float, p_high: float, low: float, high: float) -> bool:
    """True only when both intervals sit wholly on opposite sides of alpha."""
    reported_significant, reported_null = p_high <= ALPHA + _EPS, p_low >= ALPHA - _EPS
    return (reported_significant and low > ALPHA) or (
        reported_null and not reported_significant and high < ALPHA
    )


def proven_inconsistent(claim: StatClaim) -> bool:
    """Wrong decision under both the two-tailed and the one-tailed reading."""
    two, one = check_p(claim), check_p(claim, one_tailed=True)
    return not two.consistent and not one.consistent and two.decision_error and one.decision_error


def grim_consistent(mean: str, n: int, items: int = 1) -> bool:
    """GRIM (Brown & Heathers 2017): can `n * items` integers average to the printed mean?"""
    cells = n * items
    low, high = rounding_interval(mean)
    nearest = round(float(mean) * cells)
    return any(low - _EPS <= k / cells <= high + _EPS for k in (nearest - 1, nearest, nearest + 1))


def grim_informative(mean: str, n: int, items: int = 1) -> bool:
    """GRIM can only rule anything out when integer means are coarser than the rounding."""
    return bool(n * items < 10 ** decimals(mean))


def percent_consistent(count: int, total: int, percent: str) -> bool:
    low, high = rounding_interval(percent)
    return low - _EPS <= 100 * count / total <= high + _EPS
