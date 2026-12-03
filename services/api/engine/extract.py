"""Extractors over the document model: statistics, sample sizes, means, counts, design markers."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import cast

from engine.docmodel import Doc, Leaf, Role
from engine.stats import Comparator, StatClaim, Test

_NUM = r"\d[\d,]*(?:\.\d+)?|\.\d+"
_SIGNED = rf"[-−–]?\s?(?:{_NUM})"
_P = rf"p(?:-?\s?values?)?\s*(?P<cmp>[=<>])\s*(?P<p>0?\.\d+)"
_GAP = r"\s*[,;]\s*(?:[^.();]{0,40}?[,;]\s*)?"
_STAT = re.compile(
    rf"""(?<![A-Za-z])(?:
        (?P<t>t)\s*\(\s*(?P<t_df>{_NUM})\s*\) |
        (?P<F>F)\s*\(\s*(?P<f_df1>{_NUM})\s*[,;]\s*(?P<f_df2>{_NUM})\s*\) |
        (?P<chi2>[χΧ]\s?2|chi-?square[d]?)\s*\(\s*(?:df\s*=\s*)?(?P<c_df>\d+)(?:\s*,\s*[nN]\s*=\s*\d[\d,]*)?\s*\) |
        (?P<r>r)\s*\(\s*(?P<r_df>\d[\d,]*)\s*\) |
        (?P<z>[zZ])
    )\s*=\s*(?P<stat>{_SIGNED}){_GAP}{_P}""",
    re.VERBOSE,
)


@dataclass(frozen=True, slots=True)
class StatMention:
    leaf_id: str
    start: int
    end: int
    claim: StatClaim
    stat_span: tuple[int, int]
    p_span: tuple[int, int]
    raw: str


def _clean(number: str) -> str:
    return number.replace(",", "").replace("−", "-").replace("–", "-").replace(" ", "")


def stats_in(leaf: Leaf) -> list[StatMention]:
    found = []
    for m in _STAT.finditer(leaf.text):
        test = next(k for k in ("t", "F", "chi2", "r", "z") if m[k])
        df1 = m["t_df"] or m["f_df1"] or m["c_df"] or m["r_df"] or ""
        claim = StatClaim(
            test=cast(Test, test), df1=_clean(df1), df2=_clean(m["f_df2"] or ""),
            statistic=_clean(m["stat"]), comparator=cast(Comparator, m["cmp"]), p=_clean(m["p"]),
        )  # fmt: skip
        if test == "r" and abs(float(claim.statistic)) >= 1:
            continue
        found.append(
            StatMention(leaf.id, m.start(), m.end(), claim, m.span("stat"), m.span("p"), m.group(0))
        )
    return found


def stat_mentions(doc: Doc) -> list[StatMention]:
    return [s for leaf in doc.where(kind="sentence") for s in stats_in(leaf)]


# --- sample sizes -----------------------------------------------------------------------------

_PEOPLE = (
    r"participants?|patients?|students?|subjects?|respondents?|adults?|children|adolescents?|"
    r"women|men|individuals|undergraduates?|volunteers?|nurses?|teachers?|people|workers|"
    r"employees|athletes|players|physicians|residents|mothers|parents|infants|users"
)
_INT = r"(?P<n>\d{1,3}(?:,\d{3})+|\d{2,6})"
_SAMPLE = re.compile(
    rf"(?:(?<![A-Za-z])[Nn]\s*=\s*{_INT}(?![.\d])"
    rf"|{_INT.replace('?P<n>', '?P<m>')}\s+(?:[\w-]+\s+){{0,3}}?(?P<noun>{_PEOPLE})\b)"
)


@dataclass(frozen=True, slots=True)
class SampleMention:
    leaf_id: str
    start: int
    end: int
    value: int
    noun: str


def samples_in(leaf: Leaf) -> list[SampleMention]:
    found = []
    for m in _SAMPLE.finditer(leaf.text):
        group = "n" if m["n"] else "m"
        value = int(m[group].replace(",", ""))
        found.append(SampleMention(leaf.id, *m.span(group), value, (m["noun"] or "").lower()))
    return found


def sample_mentions(doc: Doc, roles: set[Role] | None = None) -> list[SampleMention]:
    return [s for leaf in doc.where(roles) if leaf.kind != "cell" for s in samples_in(leaf)]


def integers_in(text: str) -> set[int]:
    return {int(x.replace(",", "")) for x in re.findall(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?![\d.])|(?<![\d.])\d+(?![\d.]*\d)", text)}


# --- means, counts and percentages ------------------------------------------------------------

_MEAN = re.compile(
    rf"(?<![A-Za-z])(?:M|[Mm]ean)\s*=\s*(?P<mean>\d+\.\d{{1,3}})(?=[^.\d]|\.\D|\.?$)"
)
_N_NEAR = re.compile(r"(?<![A-Za-z])[Nn]\s*=\s*(\d+)(?![.\d])")
_COUNT_PERCENT = re.compile(
    r"(?<![\d.,/])(?P<count>\d{1,5})\s*"
    r"(?:(?:\w+\s+){0,2}\(\s*|/\s*(?P<slash>\d{1,5})\s*[,;(]+\s*)"
    r"(?P<pct>\d{1,2}(?:\.\d{1,2})?)\s?%"
)


@dataclass(frozen=True, slots=True)
class MeanMention:
    leaf_id: str
    start: int
    end: int
    mean: str
    n: int


def mean_mentions(doc: Doc) -> Iterator[MeanMention]:
    """Means printed with their own n in the same sentence."""
    for leaf in doc.where(kind="sentence"):
        sizes = [int(x) for x in _N_NEAR.findall(leaf.text)]
        if len(set(sizes)) != 1:
            continue
        for m in _MEAN.finditer(leaf.text):
            yield MeanMention(leaf.id, *m.span("mean"), m["mean"], sizes[0])


@dataclass(frozen=True, slots=True)
class CountPercent:
    leaf_id: str
    count_span: tuple[int, int]
    pct_span: tuple[int, int]
    count: int
    percent: str
    slash_total: int | None


def count_percents(leaf: Leaf) -> list[CountPercent]:
    return [
        CountPercent(
            leaf.id, m.span("count"), m.span("pct"), int(m["count"]), m["pct"],
            int(m["slash"]) if m["slash"] else None,
        )
        for m in _COUNT_PERCENT.finditer(leaf.text)
    ]  # fmt: skip


# --- design -----------------------------------------------------------------------------------

RANDOMIZATION = re.compile(
    r"random(?:ly|i[sz]ed|i[sz]ation)\b[^.]{0,60}\b(?:assign|allocat|block|sequence|generat|divid|group|arm|stratif)"
    r"|(?:assign|allocat|divid)\w*[^.]{0,60}\brandom"
    r"|allocation (?:was )?conceal|conceal\w* (?:of )?allocation|sealed[^.]{0,20}envelope"
    r"|(?:random number|computer-generated|randomi[sz]ation (?:list|sequence|schedule|code))"
    r"|\b(?:double|single|triple|assessor|observer)[- ]?blind"
    r"|\b(?:blinded|masked) (?:to|assessor)|(?:were|was|remained) (?:blinded|masked|blind to)",
    re.I,
)
RCT_CLAIM = re.compile(
    r"random(?:i[sz]ed)\b[^.]{0,40}\b(?:trial|study|experiment|crossover|cross-over)|\bRCT\b"
    r"|randomly (?:assigned|allocated)|were randomi[sz]ed",
    re.I,
)
_CORRELATIONAL = re.compile(
    r"cross[- ]sectional|correlational|observational (?:study|design)|(?:online )?questionnaire survey", re.I
)
_EXPERIMENTAL = re.compile(
    r"random(?:ly|i[sz]ed|i[sz]ation)\b[^.]{0,40}(?:assign|allocat|trial)|control group|"
    r"intervention group|experimental (?:group|condition)",
    re.I,
)


def is_correlational(doc: Doc) -> bool:
    """Cross-sectional or correlational by its own description, with no experimental arm."""
    front = doc.text({"title", "abstract", "methods"})
    return bool(_CORRELATIONAL.search(front)) and not _EXPERIMENTAL.search(
        doc.text({"title", "abstract", "methods"})
    )
