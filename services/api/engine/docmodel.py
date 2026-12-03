"""Canonical document model and the JATS parser that produces it.

A document is an ordered tuple of leaves (title, headings, sentences, captions, table cells).
Leaf ids come from structural position, so they survive edits elsewhere in the document.
"""

import hashlib
import re
from collections.abc import Callable, Iterable, Iterator
from dataclasses import asdict, dataclass, field, replace
from typing import Any, Literal, NamedTuple

from lxml import etree

from engine.text import sentence_spans

Kind = Literal["title", "heading", "sentence", "caption", "cell"]
Role = Literal["title", "abstract", "introduction", "methods", "results", "discussion", "other"]

_ROLE_PATTERNS: tuple[tuple[Role, re.Pattern[str]], ...] = (
    (
        "methods",
        re.compile(r"method|participants|procedure|materials|statistical anal|design\b", re.I),
    ),
    ("results", re.compile(r"result|findings", re.I)),
    ("discussion", re.compile(r"discussion|conclusion|limitation|implication", re.I)),
    ("introduction", re.compile(r"introduction|background|hypothes|literature", re.I)),
)
_MARK_TAGS = {"italic": "i", "bold": "b", "sup": "sup", "sub": "sub"}
_SKIPPED_INLINE = frozenset(
    {"fn", "label", "graphic", "inline-graphic", "media", "tex-math", "alt-text"}
)


class Mark(NamedTuple):
    """Inline formatting over [start, end) of a leaf's text."""

    start: int
    end: int
    tag: str


@dataclass(frozen=True, slots=True)
class Leaf:
    id: str
    kind: Kind
    text: str
    role: Role
    block: str
    marks: tuple[Mark, ...] = ()
    tail: str = ""
    level: int = 0
    row: int = 0
    col: int = 0
    header: bool = False
    colspan: int = 1
    rowspan: int = 1

    def splice(self, start: int, end: int, text: str) -> "Leaf":
        """Replace [start, end), keeping the marks that do not touch the edit."""
        shift = len(text) - (end - start)
        marks = [m for m in self.marks if m.end <= start]
        marks += [Mark(m.start + shift, m.end + shift, m.tag) for m in self.marks if m.start >= end]
        return replace(self, text=self.text[:start] + text + self.text[end:], marks=tuple(marks))


@dataclass(frozen=True, slots=True)
class PaperMeta:
    pmcid: str
    doi: str
    title: str
    journal: str
    year: str
    authors: tuple[str, ...]
    license_url: str
    source_url: str
    jats_sha256: str


@dataclass(frozen=True, slots=True)
class Doc:
    meta: PaperMeta
    leaves: tuple[Leaf, ...]
    _index: dict[str, int] = field(default_factory=dict, repr=False, compare=False)

    def __post_init__(self) -> None:
        self._index.update({leaf.id: i for i, leaf in enumerate(self.leaves)})

    def __contains__(self, leaf_id: str) -> bool:
        return leaf_id in self._index

    def leaf(self, leaf_id: str) -> Leaf:
        return self.leaves[self._index[leaf_id]]

    def position(self, leaf_id: str) -> int:
        return self._index[leaf_id]

    def where(
        self, role: Role | Iterable[Role] | None = None, kind: Kind | None = None
    ) -> Iterator[Leaf]:
        roles = {role} if isinstance(role, str) else set(role) if role else None
        for leaf in self.leaves:
            if (roles is None or leaf.role in roles) and (kind is None or leaf.kind == kind):
                yield leaf

    def text(self, role: Role | Iterable[Role] | None = None) -> str:
        return " ".join(leaf.text for leaf in self.where(role))

    def map_leaf(self, leaf_id: str, change: Callable[[Leaf], Leaf]) -> "Doc":
        i = self._index[leaf_id]
        return replace(
            self,
            leaves=(*self.leaves[:i], change(self.leaves[i]), *self.leaves[i + 1 :]),
            _index={},
        )

    def without(self, leaf_ids: Iterable[str]) -> "Doc":
        drop = set(leaf_ids)
        return replace(self, leaves=tuple(x for x in self.leaves if x.id not in drop), _index={})

    def to_dict(self) -> dict[str, Any]:
        return {"meta": asdict(self.meta), "leaves": [asdict(leaf) for leaf in self.leaves]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Doc":
        meta = data["meta"] | {"authors": tuple(data["meta"]["authors"])}
        leaves = tuple(
            Leaf(**(leaf | {"marks": tuple(Mark(*m) for m in leaf["marks"])}))
            for leaf in data["leaves"]
        )
        return cls(PaperMeta(**meta), leaves)


# --- JATS parsing -----------------------------------------------------------------------------


class RichText(NamedTuple):
    text: str
    marks: tuple[Mark, ...]

    def slice(self, start: int, end: int) -> "RichText":
        marks = tuple(
            Mark(max(m.start, start) - start, min(m.end, end) - start, m.tag)
            for m in self.marks
            if m.start < end and m.end > start
        )
        return RichText(self.text[start:end], marks)


def _local(element: etree._Element) -> str:
    return etree.QName(element).localname if isinstance(element.tag, str) else ""


def _runs(element: etree._Element, tags: frozenset[str]) -> Iterator[tuple[str, frozenset[str]]]:
    name = _local(element)
    if name in _SKIPPED_INLINE or not name:
        return
    if name in _MARK_TAGS:
        tags |= {_MARK_TAGS[name]}
    elif name == "xref" and element.get("ref-type") == "bibr":
        tags |= {"cite"}
    if element.text:
        yield element.text, tags
    for child in element:
        yield from _runs(child, tags)
        if child.tail:
            yield child.tail, tags


def rich_text(element: etree._Element) -> RichText:
    """Flatten an inline element to whitespace-normalised text plus formatting marks."""
    chars: list[tuple[str, frozenset[str]]] = []
    for raw, tags in _runs(element, frozenset()):
        for char in raw:
            if char.isspace() or char == "\u200b":
                if chars and chars[-1][0] != " ":
                    chars.append((" ", tags))
            else:
                chars.append((char, tags))
    while chars and chars[-1][0] == " ":
        chars.pop()
    marks: list[Mark] = []
    for tag in ("i", "b", "sup", "sub", "cite"):
        start: int | None = None
        for i, (_, tags) in enumerate([*chars, ("", frozenset())]):
            if tag in tags and start is None:
                start = i
            elif tag not in tags and start is not None:
                marks.append(Mark(start, i, tag))
                start = None
    return RichText("".join(c for c, _ in chars), tuple(sorted(marks)))


def classify_role(title: str, inherited: Role) -> Role:
    for role, pattern in _ROLE_PATTERNS:
        if pattern.search(title):
            return role
    return inherited


class _Builder:
    """Accumulates leaves while walking a JATS tree."""

    def __init__(self) -> None:
        self.leaves: list[Leaf] = []
        self._paragraphs = 0
        self._tables = 0
        self._headings = 0

    def heading(self, rich: RichText, role: Role, level: int) -> None:
        self._headings += 1
        leaf_id = f"h{self._headings}"
        self.leaves.append(
            Leaf(leaf_id, "heading", rich.text, role, leaf_id, rich.marks, level=level)
        )

    def paragraph(self, rich: RichText, role: Role, kind: Kind = "sentence") -> None:
        if not rich.text:
            return
        self._paragraphs += 1
        block = f"p{self._paragraphs}"
        for i, (start, end) in enumerate(sentence_spans(rich.text), 1):
            raw = rich.text[start:end]
            body = raw.rstrip()
            piece = rich.slice(start, start + len(body))
            self.leaves.append(
                Leaf(f"{block}.s{i}", kind, body, role, block, piece.marks, tail=raw[len(body) :])
            )

    def table(self, wrap: etree._Element, role: Role) -> None:
        table = next(wrap.iter("{*}table"), None)
        if table is None:
            return
        self._tables += 1
        block = f"t{self._tables}"
        label, caption = wrap.find("{*}label"), wrap.find("{*}caption")
        parts = [rich_text(label).text if label is not None else f"Table {self._tables}"]
        if caption is not None:
            parts.append(rich_text(caption).text)
        self.leaves.append(
            Leaf(
                f"{block}.caption",
                "caption",
                ". ".join(p.rstrip(".") for p in parts if p),
                role,
                block,
            )
        )
        for r, row in enumerate(table.iter("{*}tr")):
            in_head = any(_local(a) == "thead" for a in row.iterancestors())
            for c, cell in enumerate(x for x in row if _local(x) in ("td", "th")):
                rich = rich_text(cell)
                self.leaves.append(
                    Leaf(
                        f"{block}.r{r}.c{c}", "cell", rich.text, role, block, rich.marks,
                        row=r, col=c, header=in_head,
                        colspan=_span(cell, "colspan"), rowspan=_span(cell, "rowspan"),
                    )
                )  # fmt: skip

    def section(self, section: etree._Element, role: Role, level: int) -> None:
        title = section.find("{*}title")
        if title is not None:
            rich = rich_text(title)
            role = classify_role(rich.text, role)
            if rich.text:
                self.heading(rich, role, level)
        self.blocks(section, role, level)

    def blocks(self, parent: etree._Element, role: Role, level: int) -> None:
        for child in parent:
            name = _local(child)
            if name == "sec":
                self.section(child, role, level + 1)
            elif name == "p":
                self._paragraph_element(child, role)
            elif name == "table-wrap":
                self.table(child, role)
            elif name in ("list", "boxed-text", "disp-quote", "list-item"):
                self.blocks(child, role, level)

    def _paragraph_element(self, p: etree._Element, role: Role) -> None:
        """Emit the paragraph's prose, then any tables or lists nested inside it."""
        nested = [x for x in p if _local(x) in ("table-wrap", "fig", "list", "boxed-text")]
        for element in nested:
            _detach(element)
        self.paragraph(rich_text(p), role)
        for element in nested:
            if _local(element) == "table-wrap":
                self.table(element, role)
            elif _local(element) != "fig":
                self.blocks(element, role, 1)


def _span(cell: etree._Element, name: str) -> int:
    value = cell.get(name) or "1"
    return int(value) if value.isdigit() else 1


def _detach(element: etree._Element) -> None:
    """Remove an element but keep the text that follows it."""
    parent, previous = element.getparent(), element.getprevious()
    assert parent is not None  # noqa: S101
    tail, element.tail = element.tail or "", None
    if previous is not None:
        previous.tail = (previous.tail or "") + tail
    else:
        parent.text = (parent.text or "") + tail
    parent.remove(element)


def parse_xml(xml: bytes) -> etree._Element:
    parser = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)
    return etree.fromstring(xml, parser)


def license_url(root: etree._Element) -> str:
    """The Creative Commons URL declared in the article's own <license> element, or ''."""
    for element in root.iterfind(".//{*}permissions/{*}license"):
        blob = etree.tostring(element, encoding="unicode")
        match = re.search(r"https?://creativecommons\.org/[\w./-]+", blob)
        if match:
            return match.group(0).rstrip("./") + "/"
    return ""


def _meta(root: etree._Element, xml: bytes) -> PaperMeta:
    def text(path: str) -> str:
        element = root.find(path)
        return rich_text(element).text if element is not None else ""

    ids = {
        e.get("pub-id-type"): (e.text or "").strip()
        for e in root.iterfind(".//{*}article-meta/{*}article-id")
    }
    pmcid = ids.get("pmcid") or ids.get("pmc") or ids.get("pmcaid") or ""
    pmcid = pmcid if pmcid.startswith("PMC") else f"PMC{pmcid}"
    authors = []
    for contrib in root.iterfind(".//{*}article-meta/{*}contrib-group/{*}contrib"):
        name = contrib.find("{*}name")
        if contrib.get("contrib-type") == "author" and name is not None:
            parts = (name.findtext("{*}given-names"), name.findtext("{*}surname"))
            authors.append(" ".join(p.strip() for p in parts if p))
    return PaperMeta(
        pmcid=pmcid,
        doi=ids.get("doi", ""),
        title=text(".//{*}title-group/{*}article-title"),
        journal=text(".//{*}journal-title"),
        year=text(".//{*}article-meta/{*}pub-date/{*}year"),
        authors=tuple(authors),
        license_url=license_url(root),
        source_url=f"https://europepmc.org/article/PMC/{pmcid}",
        jats_sha256=hashlib.sha256(xml).hexdigest(),
    )


def parse_jats(xml: bytes) -> Doc:
    root = parse_xml(xml)
    meta = _meta(root, xml)
    builder = _Builder()
    builder.leaves.append(Leaf("title", "title", meta.title, "title", "title"))
    abstract = next(
        (a for a in root.iterfind(".//{*}article-meta/{*}abstract") if not a.get("abstract-type")),
        None,
    )
    if abstract is not None:
        builder.heading(RichText("Abstract", ()), "abstract", 1)
        _abstract(builder, abstract)
    body = root.find(".//{*}body")
    if body is not None:
        builder.blocks(body, "other", 0)
    return Doc(meta, tuple(builder.leaves))


def _abstract(builder: _Builder, abstract: etree._Element) -> None:
    """Abstract sub-headings never change the role: it all stays 'abstract'."""
    for child in abstract:
        if _local(child) == "p":
            builder.paragraph(rich_text(child), "abstract")
        elif _local(child) == "sec":
            title = child.find("{*}title")
            if title is not None:
                builder.heading(rich_text(title), "abstract", 2)
            for p in child.iterfind("{*}p"):
                builder.paragraph(rich_text(p), "abstract")
