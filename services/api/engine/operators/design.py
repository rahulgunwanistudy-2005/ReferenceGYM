"""Operators that damage the study design or over-read it."""

import re
from abc import abstractmethod
from random import Random
from typing import ClassVar

from engine.docmodel import Doc, Leaf, Role
from engine.extract import RANDOMIZATION, RCT_CLAIM, is_correlational
from engine.operators.base import FlawClass, Mutation, Operator, OracleResult, Severity, Site
from engine.operators.deletion import deletion


class PatternOmission(Operator):
    """Delete every sentence matching a pattern, while something else still requires it."""

    flaw_class: ClassVar[FlawClass] = "design"
    omission = True
    roles: ClassVar[frozenset[Role]]
    pattern: ClassVar[re.Pattern[str]]
    max_sentences: ClassVar[int]
    rationale: ClassVar[str]

    @abstractmethod
    def claim(self, doc: Doc) -> Leaf | None:
        """The passage that makes the missing information necessary."""

    def matches(self, doc: Doc) -> list[Leaf]:
        return [x for x in doc.where(self.roles) if self.pattern.search(x.text)]

    def applicable(self, doc: Doc) -> list[Site]:
        claim, hits = self.claim(doc), self.matches(doc)
        if claim is None or not 1 <= len(hits) <= self.max_sentences:
            return []
        if any(h.kind != "sentence" for h in hits):
            return []
        return [Site(tuple(h.id for h in hits), {"claim": claim.id})]

    def mutate(self, doc: Doc, site: Site, rng: Random) -> Mutation | None:
        edits = deletion(doc, site.leaf_ids)
        if edits is None:
            return None
        claim = doc.leaf(site.payload["claim"])
        return self._mutation(
            edits,
            " ".join(doc.leaf(x).text for x in site.leaf_ids), "", self.rationale,
            claim=claim.id, claim_where="title" if claim.role == "title" else "paper",
        )  # fmt: skip

    def oracle(self, original: Doc, mutated: Doc, mutation: Mutation) -> OracleResult:
        before, after = self.matches(original), self.matches(mutated)
        claim = self.claim(mutated)
        return OracleResult(
            bool(before) and not after and claim is not None,
            {
                "still_claimed": claim.text if claim else "",
                "sentences_before": len(before),
                "sentences_after": len(after),
                "sections_searched": sorted(self.roles),
            },
        )


class OmitRandomization(PatternOmission):
    id = "OMIT_RANDOMIZATION"
    title = "The paper never says how people were randomised"
    severity: ClassVar[Severity] = 3
    roles = frozenset({"methods"})
    pattern = RANDOMIZATION
    max_sentences = 4
    rationale = (
        "The paper claims a randomised design, but Methods does not describe how the random order "
        "was made, whether allocation was concealed, or who was blinded."
    )
    coach_template = (
        "The {claim_where} calls this a randomised study, but Methods never says how the random "
        "order was made, who was kept from knowing it, or who was blinded. For any trial, look for "
        "three things: sequence, concealment, blinding. If you cannot point to the sentence, ask."
    )

    def claim(self, doc: Doc) -> Leaf | None:
        if "protocol" in doc.meta.title.lower():
            return None
        return next((x for x in doc.where({"title", "abstract"}) if RCT_CLAIM.search(x.text)), None)


class OmitSampleSize(PatternOmission):
    id = "OMIT_SAMPLE_SIZE"
    title = "The sample size is never justified"
    severity: ClassVar[Severity] = 2
    roles = frozenset({"methods", "results"})
    pattern = re.compile(
        # Wide on purpose: anything left over that hints at a calculation would undo the flaw.
        r"sample[- ]sizes?\b|(?:required|minimum|target|necessary|adequate) (?:sample|number)|"
        r"\bpower(?:ed)? (?:anal|calc|of|to)|statistical power|G\s?\*?\s?Power|a priori|\d\s?% power|"
        r"Cochran|Yamane|Slovin|Krejcie|Raosoft|OpenEpi|Epi ?Info|margin of error|rule of thumb|"
        r"effect size (?:of|was set)|(?:drop-?out|attrition|non-?response) rate|this requirement|"
        r"(?:observations|participants|cases|events) (?:per|for each) (?:predictor|variable|item)|"
        r"participant-to-item|exceed\w* (?:the|this) (?:minimum|required)|"
        r"^(?:The|This) calculation\b|^Assuming\b|confidence level",
        re.I,
    )
    max_sentences = 6
    rationale = (
        "The paper tests hypotheses on this sample but never says how its size was chosen: no "
        "calculation, no target and no power analysis."
    )
    coach_template = (
        "The paper runs significance tests but never says why it has this many people. Search "
        "Methods for “sample size” or “power”. If neither is there, ask what effect the study could "
        "have detected."
    )

    def applicable(self, doc: Doc) -> list[Site]:
        """A sentence that says no calculation was made is honest; removing it plants nothing."""
        admits = re.compile(r"\b(?:no|not|without)\b", re.I)
        sites = super().applicable(doc)
        return [s for s in sites if not any(admits.search(doc.leaf(x).text) for x in s.leaf_ids)]

    def claim(self, doc: Doc) -> Leaf | None:
        tests = re.compile(r"\bp\s*[<=>]\s*0?\.\d|statistically significant", re.I)
        return next((x for x in doc.where("results", "sentence") if tests.search(x.text)), None)


class OmitCausalCaveat(PatternOmission):
    id = "OMIT_CAUSAL_CAVEAT"
    title = "The paper never admits its design cannot show cause"
    severity: ClassVar[Severity] = 2
    # The whole paper is searched: a caveat anywhere would make this flaw unfair.
    roles = frozenset({"abstract", "introduction", "methods", "results", "discussion", "other"})
    pattern = re.compile(
        r"cross[- ]sectional[^.]*(?:caus|tempor|direction|infer)|"
        r"\b(?:caus|temporal)\w*[^.]*(?:cannot|can not|could not|can't|limit|preclud|prevent|not be|"
        r"unable|impossible|difficult|caution)|"
        r"(?:cannot|can not|could not|limit\w*|preclud\w*|prevent\w*|unable|caution|rather than|"
        r"not (?:be )?(?:\w+ )?(?:as|establish|imply|show|demonstrate|support|allow|permit))"
        r"[^.]*\bcaus(?:al|ally|ality|ation|e|es)\b|reverse caus|"
        r"(?:association|correlation)s?[^.]{0,30}(?:not|rather than|instead of)[^.]{0,20}caus",
        re.I,
    )
    max_sentences = 3
    rationale = (
        "The study is cross-sectional, but no limitation says that it cannot establish cause or "
        "the direction of an effect."
    )
    coach_template = (
        "Everything in this study was measured once, so it cannot show which came first. A sound "
        "paper says so. Read the limitations and check that the weakest point of the design is "
        "actually on the list."
    )

    def claim(self, doc: Doc) -> Leaf | None:
        if not is_correlational(doc):
            return None
        design = re.compile(r"cross[- ]sectional", re.I)
        return next(
            (x for x in doc.where({"title", "abstract", "methods"}) if design.search(x.text)), None
        )


_BE = r"(?P<be>is|are|was|were)"
_ADV = r"(?P<adv>(?:significantly|strongly|independently|consistently|closely|directly)\s+)?"
_ASSOCIATIONAL = re.compile(
    rf"\b{_BE}\s+(?:also\s+)?{_ADV}(?P<sign>positively|negatively|inversely)?\s*"
    r"(?:associated|correlated|related|linked)\s+(?:with|to)\b"
    r"(?:\s+(?P<level>higher|greater|increased|lower|reduced|decreased|better|worse|poorer)\b)?",
    re.I,
)
_CAUSAL = re.compile(
    r"\b(?:caus(?:es?|ed|ing)|increases|increased|reduces|reduced|leads? to|led to|drives?|drove|"
    r"results? in|resulted in|produces?d?|effect of|influence[sd]?)\b",
    re.I,
)
_HEDGE = re.compile(
    r"\b(not|no|whether|may|might|could|hypothes\w+|if|previous|prior|et al|studies have|non)\b",
    re.I,
)
# A sentence that cites someone is about their finding, not this study's.
_CITATION = re.compile(
    r"\[\d|\(\D{2,60}\b(?:19|20)\d\d[a-z]?\)|\btheor(?:y|ies)\b|\bmodel, in which\b", re.I
)


def _causal_phrase(m: re.Match[str]) -> str:
    """The causal verb phrase that replaces an associational one, with matching number and tense."""
    plural, past = m["be"].lower() in ("are", "were"), m["be"].lower() in ("was", "were")

    def verb(base: str, third: str, past_form: str) -> str:
        return past_form if past else base if plural else third

    sign = (m["sign"] or "").lower()
    if m["level"]:
        return f"{verb('cause', 'causes', 'caused')} {m['level']}"
    if sign == "positively":
        return f"directly {verb('increase', 'increases', 'increased')}"
    if sign in ("negatively", "inversely"):
        return f"directly {verb('reduce', 'reduces', 'reduced')}"
    return f"{verb('have', 'has', 'had')} a direct causal effect on"


class CausalOverclaim(Operator):
    """Turn one associational sentence of a correlational study into a causal one."""

    id = "CAUSAL_OVERCLAIM"
    title = "A causal claim from correlational data"
    flaw_class: ClassVar[FlawClass] = "inference"
    severity: ClassVar[Severity] = 3
    coach_template = (
        "The sentence says one thing “{phrase}” another, but the study is cross-sectional: nobody was "
        "assigned to anything, and everything was measured once. When you meet a causal verb, go "
        "back to the design and ask what was manipulated."
    )

    def applicable(self, doc: Doc) -> list[Site]:
        if not is_correlational(doc):
            return []
        return [
            Site((x.id,))
            for x in doc.where({"abstract", "discussion"}, "sentence")
            if len(_ASSOCIATIONAL.findall(x.text)) == 1
            and not _CAUSAL.search(x.text)
            and not _HEDGE.search(x.text)
            and not _CITATION.search(x.text)
        ]

    def mutate(self, doc: Doc, site: Site, rng: Random) -> Mutation | None:
        leaf = doc.leaf(site.leaf_ids[0])
        match = _ASSOCIATIONAL.search(leaf.text)
        assert match is not None  # noqa: S101
        phrase = _causal_phrase(match)
        return self._rewrite(
            doc, leaf.id, match.span(), phrase,
            f"“{match.group(0)}” became “{phrase}”. The design is correlational, so it cannot "
            "support a causal claim.",
            phrase=phrase, original_phrase=match.group(0),
        )  # fmt: skip

    def oracle(self, original: Doc, mutated: Doc, mutation: Mutation) -> OracleResult:
        leaf_id = mutation.edits[0].leaf_id
        before, after = original.leaf(leaf_id).text, mutated.leaf(leaf_id).text
        proven = (
            is_correlational(mutated)
            and not _CAUSAL.search(before)
            and bool(_CAUSAL.search(after))
            and not _HEDGE.search(after)
        )
        marker = _CAUSAL.search(after)
        return OracleResult(
            proven,
            {
                "design": "correlational", "causal_marker": marker.group(0) if marker else "",
                "original_wording": mutation.slots["original_phrase"],
            },
        )  # fmt: skip
