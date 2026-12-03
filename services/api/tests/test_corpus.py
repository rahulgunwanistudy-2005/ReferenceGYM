import gzip
from pathlib import Path

import httpx
import pytest

from engine import corpus
from engine.builder import verify
from engine.catalogue import CorpusError, Entry, jats_path, load_doc, load_item, load_manifest
from engine.corpus import LicenseError, PaperSource, require_cc_by
from engine.docmodel import Doc, parse_jats
from engine.operators import OPERATORS
from tests.papers import LICENSE, SURVEY_XML, TRIAL_XML, jats

ENTRIES = load_manifest()


@pytest.mark.parametrize(
    "url",
    [
        "https://creativecommons.org/licenses/by-nc/4.0/",
        "https://creativecommons.org/licenses/by-nd/4.0/",
        "https://creativecommons.org/licenses/by-nc-nd/4.0/",
        "https://creativecommons.org/licenses/by-sa/4.0/",
        "https://example.com/licenses/by/4.0/",
        "",
    ],
)
def test_anything_but_cc_by_is_refused(url: str) -> None:
    with pytest.raises(LicenseError):
        require_cc_by("cc by", jats("T", "A.", license_url=url))


@pytest.mark.parametrize("licence", ["cc by-nc", "cc by-nd", "cc0", "", "unknown"])
def test_metadata_must_also_say_cc_by(licence: str) -> None:
    with pytest.raises(LicenseError):
        require_cc_by(licence, SURVEY_XML)
    assert require_cc_by("CC BY", SURVEY_XML) == LICENSE


def test_documents_round_trip() -> None:
    doc = parse_jats(TRIAL_XML)
    assert Doc.from_dict(doc.to_dict()) == doc


def _source(handler: httpx.MockTransport) -> PaperSource:
    return PaperSource(httpx.Client(transport=handler), attempts=2)


def test_source_searches_then_fetches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(corpus.time, "sleep", lambda _: None)
    calls: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        if len(calls) == 1:
            return httpx.Response(503)
        if "ebi.ac.uk" in request.url.host:
            record = {"pmcid": "PMC1", "license": "cc by"}
            return httpx.Response(200, json={"resultList": {"result": [record]}})
        return httpx.Response(200, content=b"<pmc-articleset>" + SURVEY_XML + b"</pmc-articleset>")

    source = _source(httpx.MockTransport(handle))
    record = next(source.search("sleep", 1))
    assert parse_jats(source.full_text(record["pmcid"])).meta.pmcid == "PMC1"
    assert len(calls) == 3


def test_source_reports_missing_text_and_client_errors() -> None:
    empty = _source(httpx.MockTransport(lambda r: httpx.Response(200, content=b"<none/>")))
    with pytest.raises(LookupError):
        empty.full_text("PMC9")
    denied = _source(httpx.MockTransport(lambda r: httpx.Response(404)))
    with pytest.raises(httpx.HTTPStatusError):
        denied.full_text("PMC9")


def test_corpus_is_present() -> None:
    assert len(ENTRIES) >= 20
    assert len({e.pmcid for e in ENTRIES}) == len(ENTRIES)


@pytest.mark.parametrize("entry", ENTRIES, ids=[e.pmcid for e in ENTRIES])
def test_every_committed_flaw_is_proven(entry: Entry) -> None:
    item = load_item(entry)
    assert "://creativecommons.org/licenses/by/" in item.doc.meta.license_url
    assert verify(item)
    assert {f.operator for f in item.flaws} <= set(OPERATORS)


def test_a_tampered_file_is_refused(tmp_path: Path) -> None:
    entry = ENTRIES[0]
    path = jats_path(entry.pmcid, tmp_path)
    path.parent.mkdir(parents=True)
    path.write_bytes(gzip.compress(SURVEY_XML))
    with pytest.raises(CorpusError):
        load_doc(entry, tmp_path)
