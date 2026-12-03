"""Operators whose oracle is arithmetic on a printed statistic."""

from bisect import bisect_left
from dataclasses import replace
from random import Random
from typing import ClassVar

from engine.docmodel import Doc, Leaf
from engine.extract import MeanMention, StatMention, mean_mentions, stat_mentions, stats_in
from engine.operators.base import FlawClass, Mutation, Operator, OracleResult, Severity, Site
from engine.stats import (
    ALPHA,
    StatClaim,
    check_p,
    decimals,
    grim_consistent,
    grim_informative,
    proven_inconsistent,
)


def format_p(p: float) -> str:
    return "p < .001" if p < 0.001 else f"p = {p:.3f}".replace("0.", ".")


def format_test(claim: StatClaim) -> str:
    symbol = {"chi2": "χ²"}.get(claim.test, claim.test)
    df = f"({', '.join(x for x in (claim.df1, claim.df2) if x)})" if claim.df1 else ""
    return f"{symbol}{df} = {claim.statistic}"


class StatPMismatch(Operator):
    """Shrink a significant test statistic so its printed p no longer follows from it."""

    id = "STAT_P_MISMATCH"
    title = "The p-value does not follow from its test statistic"
    flaw_class: ClassVar[FlawClass] = "statistics"
    severity: ClassVar[Severity] = 3
    coach_template = (
        "The paper prints {test} with {printed}. Recompute it: p = {recomputed} (two-tailed), which "
        "is not significant at .05. Before trusting any APA-style result, recompute p from the "
        "statistic and its degrees of freedom."
    )

    def applicable(self, doc: Doc) -> list[Site]:
        return [
            Site((s.leaf_id,), {"start": s.start})
            for s in stat_mentions(doc)
            if check_p(s.claim).consistent and check_p(s.claim).significant
        ]

    def mutate(self, doc: Doc, site: Site, rng: Random) -> Mutation | None:
        mention = _stat_at(doc.leaf(site.leaf_ids[0]), site.payload["start"])
        # Prefer small edits: the closest few values that are provably wrong. A smaller statistic
        # only raises p, so once one is wrong the rest are too.
        weaker = _weaker(mention.claim)
        first = bisect_left(weaker, True, key=_plainly_wrong)
        candidates = weaker[first : first + 12]
        if not candidates:
            return None
        claim = rng.choice(candidates)
        recomputed = check_p(claim).recomputed
        raw = doc.leaf(mention.leaf_id).text[slice(*mention.stat_span)]
        lead = raw[: len(raw) - len(raw.lstrip("-−– "))]
        printed = f"p {claim.comparator} {claim.p}"
        return self._rewrite(
            doc, mention.leaf_id, mention.stat_span, lead + claim.statistic.lstrip("-"),
            f"{format_test(claim)} gives {format_p(recomputed)}, but the paper reports {printed} "
            "and treats the result as significant.",
            test=format_test(claim), printed=printed, recomputed=f"{recomputed:.3f}",
            stat=claim.test, df1=claim.df1, df2=claim.df2, statistic=claim.statistic,
        )  # fmt: skip

    def oracle(self, original: Doc, mutated: Doc, mutation: Mutation) -> OracleResult:
        edit = mutation.edits[0]
        before = _stat_covering(original.leaf(edit.leaf_id), edit.start)
        after = _stat_covering(mutated.leaf(edit.leaf_id), edit.start)
        if before is None or after is None:
            return OracleResult(False, {"reason": "statistic no longer parses"})
        check = check_p(after.claim)
        return OracleResult(
            check_p(before.claim).consistent and proven_inconsistent(after.claim),
            {
                "reported": after.raw,
                "recomputed_p": round(check.recomputed, 5),
                "possible_p_range": [round(check.low, 5), round(check.high, 5)],
                "alpha": ALPHA,
                "original": before.raw,
            },
        )


def _plainly_wrong(claim: StatClaim) -> bool:
    """Provably inconsistent, and not so near .05 that it would round back to it."""
    return proven_inconsistent(claim) and check_p(claim).recomputed >= ALPHA + 0.01


def _stat_at(leaf: Leaf, start: int) -> StatMention:
    return next(s for s in stats_in(leaf) if s.start == start)


def _stat_covering(leaf: Leaf, offset: int) -> StatMention | None:
    return next((s for s in stats_in(leaf) if s.start <= offset < s.end), None)


def _weaker(claim: StatClaim) -> list[StatClaim]:
    """The same claim with smaller statistics, largest first, at the printed precision."""
    places = decimals(claim.statistic)
    step, value = 10**-places, abs(float(claim.statistic))
    sign = "-" if claim.statistic.startswith("-") else ""
    count = min(round(value / step) - 1, 4000)
    text = (f"{value - step * k:.{places}f}" for k in range(1, count))
    strip = claim.statistic.lstrip("-").startswith(".")
    return [
        replace(claim, statistic=sign + (x.lstrip("0") if strip else x))
        for x in text
        if float(x) > 0
    ]


class GrimImpossibleMean(Operator):
    """Nudge a mean of whole-number data to a value that n whole numbers cannot average to."""

    id = "GRIM_IMPOSSIBLE_MEAN"
    title = "The mean is impossible for this sample size"
    flaw_class: ClassVar[FlawClass] = "statistics"
    severity: ClassVar[Severity] = 2
    coach_template = (
        "The paper prints a mean of {mean} for n = {n} whole-number values. {mean} × {n} = {product}, "
        "which is not close enough to a whole number: the nearest possible means are {low} and "
        "{high}. This is the GRIM test. Multiply the mean by n and see if it lands on an integer."
    )

    def applicable(self, doc: Doc) -> list[Site]:
        return [
            Site((m.leaf_id,), {"start": m.start, "n": m.n})
            for m in mean_mentions(doc)
            if grim_informative(m.mean, m.n)
            and grim_consistent(m.mean, m.n)
            and _integer_scale(doc, m)
        ]

    def mutate(self, doc: Doc, site: Site, rng: Random) -> Mutation | None:
        leaf_id, start, n = site.leaf_ids[0], site.payload["start"], site.payload["n"]
        mention = next(m for m in mean_mentions(doc) if (m.leaf_id, m.start) == (leaf_id, start))
        places = decimals(mention.mean)
        step, value = 10**-places, float(mention.mean)
        options = [f"{value + step * k:.{places}f}" for k in range(-9, 10) if k]
        options = [x for x in options if float(x) > 0 and not grim_consistent(x, n)]
        if not options:
            return None
        mean = rng.choice(options)
        product = float(mean) * n
        return self._rewrite(
            doc, leaf_id, (mention.start, mention.end), mean,
            f"No {n} whole numbers average to {mean}: {mean} × {n} = {product:.2f}.",
            mean=mean, n=n, product=f"{product:.2f}",
            low=f"{int(product) / n:.{places}f}", high=f"{(int(product) + 1) / n:.{places}f}",
        )  # fmt: skip

    def oracle(self, original: Doc, mutated: Doc, mutation: Mutation) -> OracleResult:
        edit, n = mutation.edits[0], mutation.slots["n"]
        before = original.leaf(edit.leaf_id).text[edit.start : edit.end]
        after = edit.text
        in_place = any(
            (m.start, m.mean, m.n) == (edit.start, after, n)
            for m in mean_mentions(mutated)
            if m.leaf_id == edit.leaf_id
        )
        proven = (
            in_place
            and grim_informative(after, n)
            and grim_consistent(before, n)
            and not grim_consistent(after, n)
        )
        return OracleResult(
            proven,
            {
                "n": n, "printed_mean": after, "product": round(float(after) * n, 3),
                "original_mean": before, "assumes": "whole-number responses, one value per person",
            },
        )  # fmt: skip


_WHOLE_NUMBER_WORDS = ("number of", "errors", "age", "years", "count", "correct answers", "times")


def _integer_scale(doc: Doc, mention: MeanMention) -> bool:
    """The sentence itself says the values are whole numbers (counts, ages in years)."""
    text = doc.leaf(mention.leaf_id).text.lower()
    return any(word in text for word in _WHOLE_NUMBER_WORDS)
