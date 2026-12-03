"""Operators that make two parts of the paper disagree."""

import re
from random import Random
from typing import ClassVar

from engine.docmodel import Doc, Leaf, Role
from engine.extract import (
    CountPercent,
    SampleMention,
    count_percents,
    integers_in,
    sample_mentions,
    samples_in,
)
from engine.operators.base import FlawClass, Mutation, Operator, OracleResult, Severity, Site
from engine.operators.deletion import deletion
from engine.stats import decimals, percent_consistent

_BODY: set[Role] = {"methods", "results", "introduction", "discussion", "other"}


class NMismatch(Operator):
    """Change the abstract's sample size so it contradicts the body."""

    id = "N_MISMATCH"
    title = "The sample size changes between the abstract and the body"
    flaw_class: ClassVar[FlawClass] = "reporting"
    severity: ClassVar[Severity] = 2
    coach_template = (
        "The abstract says {after_n}; the body says {before_n} ({where}). Write down N the first "
        "time you see it and check it again in Methods, every table and the Results."
    )

    def applicable(self, doc: Doc) -> list[Site]:
        body = sample_mentions(doc, _BODY)
        sites = []
        for leaf in doc.where("abstract", "sentence"):
            for m in samples_in(leaf):
                support = [b for b in body if b.value == m.value]
                if m.value >= 20 and support and _only_once(doc, m):
                    sites.append(
                        Site((leaf.id,), {"start": m.start, "support": support[0].leaf_id})
                    )
        return sites

    def mutate(self, doc: Doc, site: Site, rng: Random) -> Mutation | None:
        leaf = doc.leaf(site.leaf_ids[0])
        mention = next(m for m in samples_in(leaf) if m.start == site.payload["start"])
        seen = integers_in(doc.text())
        near = range(max(10, int(mention.value * 0.82)), int(mention.value * 1.22) + 2)
        options = [v for v in near if v not in seen and abs(v - mention.value) >= 2]
        if not options:
            return None
        value = rng.choice(options)
        raw = leaf.text[mention.start : mention.end]
        text = f"{value:,}" if "," in raw else str(value)
        where = {"methods": "Methods", "results": "Results"}.get(
            doc.leaf(site.payload["support"]).role, "main text"
        )
        return self._rewrite(
            doc, leaf.id, (mention.start, mention.end), text,
            f"The abstract reports {text} but the {where} reports {raw}.",
            after_n=text, before_n=raw, where=where, support=site.payload["support"],
        )  # fmt: skip

    def oracle(self, original: Doc, mutated: Doc, mutation: Mutation) -> OracleResult:
        edit = mutation.edits[0]
        old, new = (int(x.replace(",", "")) for x in (mutation.slots["before_n"], edit.text))
        body = {m.value for m in sample_mentions(mutated, _BODY)}
        abstract = {m.value for m in sample_mentions(mutated, {"abstract"})}
        was = {m.value for m in sample_mentions(original, {"abstract"})}
        proven = (
            old in was and old in body and old not in abstract
            and new in abstract and new not in integers_in(mutated.text(_BODY))
        )  # fmt: skip
        support = mutation.slots["support"]
        return OracleResult(
            proven,
            {
                "abstract_n": new,
                "body_n": old,
                "body_sentence": mutated.leaf(support).text if support in mutated else "",
            },
        )


def _only_once(doc: Doc, mention: SampleMention) -> bool:
    """The abstract states this number a single time, so one edit cannot contradict itself."""
    return sum(mention.value in integers_in(x.text) for x in doc.where("abstract")) == 1


class PercentCountMismatch(Operator):
    """Alter a percentage so it no longer equals its own count over the total."""

    id = "PERCENT_COUNT_MISMATCH"
    title = "The percentage does not match its count"
    flaw_class: ClassVar[FlawClass] = "reporting"
    severity: ClassVar[Severity] = 1
    coach_template = (
        "The paper reports {count} of {total} as {printed}%. Divide it: {count} / {total} = "
        "{actual}%. Whenever a count, a total and a percentage appear together, do the division."
    )

    def applicable(self, doc: Doc) -> list[Site]:
        totals = {m.value for m in sample_mentions(doc)}
        sites = []
        for leaf in doc.where({"abstract", "methods", "results"}, "sentence"):
            for cp in count_percents(leaf):
                total = cp.slash_total or _implied_total(cp, totals)
                if total and _checkable(cp, total):
                    sites.append(Site((leaf.id,), {"start": cp.pct_span[0], "total": total}))
        return sites

    def mutate(self, doc: Doc, site: Site, rng: Random) -> Mutation | None:
        leaf, total = doc.leaf(site.leaf_ids[0]), site.payload["total"]
        cp = next(c for c in count_percents(leaf) if c.pct_span[0] == site.payload["start"])
        value, places = float(cp.percent), decimals(cp.percent)
        shifts = [s for s in (-12, -9, -8, -7, 7, 8, 9, 12) if 1 <= value + s <= 99]
        if not shifts:
            return None
        printed = f"{value + rng.choice(shifts):.{places}f}"
        actual = f"{100 * cp.count / total:.{max(places, 1)}f}"
        return self._rewrite(
            doc, leaf.id, cp.pct_span, printed,
            f"{cp.count} of {total} is {actual}%, not {printed}%.",
            count=cp.count, total=total, printed=printed, actual=actual,
        )  # fmt: skip

    def oracle(self, original: Doc, mutated: Doc, mutation: Mutation) -> OracleResult:
        edit, total = mutation.edits[0], mutation.slots["total"]
        before = _at(original.leaf(edit.leaf_id), edit.start)
        after = _at(mutated.leaf(edit.leaf_id), edit.start)
        if before is None or after is None:
            return OracleResult(False, {"reason": "count and percentage no longer parse"})
        # Every sample size in the paper must fail, not only the one we believe is the total.
        totals = {m.value for m in sample_mentions(mutated) if m.value >= after.count} | {total}
        refuted = all(not percent_consistent(after.count, t, after.percent) for t in totals if t)
        return OracleResult(
            refuted and percent_consistent(before.count, total, before.percent),
            {
                "count": after.count, "total": total, "printed_percent": after.percent,
                "actual_percent": round(100 * after.count / total, 2),
                "totals_ruled_out": sorted(totals),
            },
        )  # fmt: skip


def _checkable(cp: CountPercent, total: int) -> bool:
    return 0 < cp.count < total and percent_consistent(cp.count, total, cp.percent)


def _implied_total(cp: CountPercent, totals: set[int]) -> int | None:
    """The single sample size in the paper that reproduces this percentage, if unique."""
    fits = [t for t in totals if t >= 20 and _checkable(cp, t)]
    return fits[0] if len(fits) == 1 else None


def _at(leaf: Leaf, start: int) -> CountPercent | None:
    return next((c for c in count_percents(leaf) if c.pct_span[0] == start), None)


# --- abstract vs results ----------------------------------------------------------------------

_FLIPS = {
    "increased": "decreased", "decreased": "increased", "increase": "decrease",
    "decrease": "increase", "increases": "decreases", "decreases": "increases",
    "higher": "lower", "lower": "higher", "greater": "smaller", "improved": "worsened",
    "positively": "negatively", "negatively": "positively", "reduced": "increased",
    "faster": "slower", "slower": "faster", "better": "worse", "worse": "better",
    "stronger": "weaker", "weaker": "stronger", "positive": "negative", "negative": "positive",
}  # fmt: skip
_UP = frozenset(
    "increased increase increases higher greater improved positively positive faster better "
    "stronger".split()
)
# Not a direction when it names a thing: "higher education", "lower limb", "positive affect".
_FIXED_PHRASE = (
    r"(?!\s+(?:education|limbs?|bound|back|extremit|income|secondary|school|grade|order|cognitive load|"
    r"class|affect|emotions?|psychology|control|feedback|tests?|cases?|attitudes?))"
)
_DIRECTION = re.compile(rf"\b({'|'.join(_FLIPS)})\b{_FIXED_PHRASE}", re.I)
_NEGATION = re.compile(
    r"\b(no|not|non|neither|nor|without|did not|whether|either|aim|hypothes\w+|should|may|might|could)\b",
    re.I,
)
_STOP = frozenset(
    "the of and in to a for with was were is are that this on by as from than between both their "
    "these which at be an had has have after during significantly significant compared group groups "
    "participants patients results study showed found associated level levels scores score".split()
)


def _terms(text: str) -> set[str]:
    words = re.findall(r"[a-z][a-z-]{3,}", text.lower())
    return {w[:6] for w in words if w not in _STOP and w not in _FLIPS}


def _directions(text: str) -> set[bool]:
    """Directions asserted in a sentence (True = up); negated sentences assert none."""
    if _NEGATION.search(text):
        return set()
    return {m.group(1).lower() in _UP for m in _DIRECTION.finditer(text)}


def _corroborating(doc: Doc, sentence: str, up: bool, overlap: float) -> list[Leaf]:
    """Results or discussion sentences about the same things that assert this direction."""
    target = _terms(sentence)
    shared = {
        leaf: len(target & _terms(leaf.text))
        for leaf in doc.where({"results", "discussion"}, "sentence")
        if _directions(leaf.text) == {up}
    }
    hits = [x for x, n in shared.items() if n >= max(3, overlap * len(target))]
    return sorted(hits, key=lambda x: -shared[x])


class AbstractResultsContradiction(Operator):
    """Reverse the direction of one effect in the abstract only."""

    id = "ABSTRACT_RESULTS_CONTRADICTION"
    title = "The abstract reverses a result"
    flaw_class: ClassVar[FlawClass] = "reporting"
    severity: ClassVar[Severity] = 3
    coach_template = (
        "The abstract says “{after_word}” where the Results say “{before_word}”. Match each claim in "
        "the abstract to the sentence in Results that supports it, and check the direction."
    )

    def applicable(self, doc: Doc) -> list[Site]:
        sites = []
        for leaf in doc.where("abstract", "sentence"):
            matches = list(_DIRECTION.finditer(leaf.text))
            if len(matches) != 1 or not _directions(leaf.text):
                continue
            up = matches[0].group(1).lower() in _UP
            support = _corroborating(doc, leaf.text, up, overlap=0.6)
            if support and not _corroborating(doc, leaf.text, not up, overlap=0.4):
                sites.append(Site((leaf.id,), {"support": support[0].id}))
        return sites

    def mutate(self, doc: Doc, site: Site, rng: Random) -> Mutation | None:
        leaf = doc.leaf(site.leaf_ids[0])
        match = _DIRECTION.search(leaf.text)
        assert match is not None  # noqa: S101
        word = match.group(1)
        flipped = _FLIPS[word.lower()]
        flipped = flipped.capitalize() if word[0].isupper() else flipped
        return self._rewrite(
            doc, leaf.id, match.span(1), flipped,
            f"The abstract now says “{flipped}”; the Results report the opposite direction.",
            before_word=word, after_word=flipped, support=site.payload["support"],
        )  # fmt: skip

    def oracle(self, original: Doc, mutated: Doc, mutation: Mutation) -> OracleResult:
        edit, support = mutation.edits[0], mutation.slots["support"]
        if support not in mutated:
            return OracleResult(False, {"reason": "supporting sentence is gone"})
        before = _directions(original.leaf(edit.leaf_id).text)
        after = _directions(mutated.leaf(edit.leaf_id).text)
        body = _directions(mutated.leaf(support).text)
        return OracleResult(
            before == body and len(after) == 1 and after.isdisjoint(body),
            {
                "abstract": mutated.leaf(edit.leaf_id).text,
                "results": mutated.leaf(support).text,
                "abstract_direction": "up" if True in after else "down",
                "results_direction": "up" if True in body else "down",
            },
        )


# --- selective outcome reporting --------------------------------------------------------------

_OUTCOME_LIST = re.compile(
    r"\b(?:outcomes?|outcome measures?|end ?points?|dependent variables?)\b"
    r"[^.]{0,30}?\b(?:were|was|included|include|are|is)\b(?P<list>[^.]+)",
    re.I,
)
_NOT_AN_OUTCOME = re.compile(
    r"\d|month|week|baseline|time ?points?|assess|measur|participants?|analy[sz]|defined|follow|"
    r"outcomes?|between|which|when|using|based",
    re.I,
)
_PHRASE_NOISE = re.compile(r"\([^)]*\)?|\[[^\]]*\]")
_LEAD_IN = re.compile(r"^(?:the|an?|changes? in|as follows|on)\s+", re.I)
_LIST_SPLIT = re.compile(r",\s*(?:and\s+)?|;\s*|\s+and\s+|\s+as well as\s+")


def listed_outcomes(doc: Doc) -> dict[str, str]:
    """Outcome phrase -> id of the Methods sentence that promises it."""
    found: dict[str, str] = {}
    for leaf in doc.where("methods", "sentence"):
        match = _OUTCOME_LIST.search(leaf.text)
        if match is None:
            continue
        for raw in _LIST_SPLIT.split(_PHRASE_NOISE.sub("", match["list"])):
            phrase = _LEAD_IN.sub("", raw.strip()).strip(" .:").lower()
            if 2 <= len(phrase.split()) <= 4 and not _NOT_AN_OUTCOME.search(phrase):
                found.setdefault(phrase, leaf.id)
    return found


def _mentions(doc: Doc, phrase: str, roles: set[Role]) -> list[Leaf]:
    pattern = re.compile(rf"\b{re.escape(phrase)}", re.I)
    return [x for x in doc.where(roles) if pattern.search(x.text)]


class SelectiveOutcome(Operator):
    """Delete the results of an outcome that Methods promised to report."""

    id = "SELECTIVE_OUTCOME"
    title = "A promised outcome is never reported"
    flaw_class: ClassVar[FlawClass] = "reporting"
    severity: ClassVar[Severity] = 3
    omission = True
    coach_template = (
        "Methods lists “{outcome}” as an outcome, but Results never reports it. Copy the outcome list "
        "out of Methods and tick each one off as you find it in Results. Whatever is left unticked "
        "is missing."
    )

    def applicable(self, doc: Doc) -> list[Site]:
        sites = []
        for phrase, promised in listed_outcomes(doc).items():
            hits = _mentions(doc, phrase, {"results"})
            abstract = _mentions(doc, phrase, {"abstract"})
            sentences = [h for h in hits if h.kind == "sentence"]
            short = all(len(h.text.split()) <= 60 for h in hits)
            if 1 <= len(hits) <= 3 and hits == sentences and short and not abstract:
                sites.append(
                    Site(tuple(h.id for h in hits), {"outcome": phrase, "promised": promised})
                )
        return sites

    def mutate(self, doc: Doc, site: Site, rng: Random) -> Mutation | None:
        edits = deletion(doc, site.leaf_ids)
        if edits is None:
            return None
        outcome = site.payload["outcome"]
        return self._mutation(
            edits,
            " ".join(doc.leaf(x).text for x in site.leaf_ids), "",
            f"Methods promises “{outcome}” as an outcome; Results never reports it.",
            outcome=outcome, promised=site.payload["promised"],
        )  # fmt: skip

    def oracle(self, original: Doc, mutated: Doc, mutation: Mutation) -> OracleResult:
        outcome, promised = mutation.slots["outcome"], mutation.slots["promised"]
        before = len(_mentions(original, outcome, {"results"}))
        after = len(_mentions(mutated, outcome, {"results"}))
        listed = promised in mutated and outcome in listed_outcomes(mutated)
        return OracleResult(
            before > 0 and after == 0 and listed,
            {
                "outcome": outcome, "mentions_in_results_before": before,
                "mentions_in_results_after": after,
                "methods_sentence": mutated.leaf(promised).text if promised in mutated else "",
            },
        )  # fmt: skip
