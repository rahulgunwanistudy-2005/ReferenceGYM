"""Europe PMC ingestion. Anything that is not plain CC BY is refused."""

import re
import time
from collections.abc import Iterator, Mapping
from typing import Any

import httpx

from engine.docmodel import Doc, license_url, parse_jats, parse_xml

BASE_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest"
_CC_BY_URL = re.compile(r"^https?://creativecommons\.org/licenses/by/\d(\.\d)?/(deed\.\w+/)?$")


class LicenseError(ValueError):
    """The paper is not licensed under plain CC BY, so it must not be adapted."""


def require_cc_by(metadata_license: str, xml: bytes) -> str:
    """Return the licence URL, or raise unless metadata and JATS both say CC BY."""
    if metadata_license.strip().lower() != "cc by":
        raise LicenseError(f"metadata licence is {metadata_license!r}, not 'cc by'")
    url = license_url(parse_xml(xml))
    if not _CC_BY_URL.match(url):
        raise LicenseError(f"JATS licence is {url!r}, not a CC BY URL")
    return url


class EuropePMC:
    """Thin client. Europe PMC drops connections often, so every request is retried."""

    def __init__(self, client: httpx.Client | None = None, attempts: int = 4) -> None:
        self._client = client or httpx.Client(timeout=20, follow_redirects=True)
        self._attempts = attempts

    def _get(self, path: str, params: Mapping[str, str | int] | None = None) -> httpx.Response:
        for attempt in range(1, self._attempts + 1):
            try:
                response = self._client.get(f"{BASE_URL}/{path}", params=params)
                response.raise_for_status()
                return response
            except (httpx.TransportError, httpx.HTTPStatusError) as error:
                client_error = (
                    isinstance(error, httpx.HTTPStatusError) and error.response.status_code < 500
                )
                if client_error or attempt == self._attempts:
                    raise
                time.sleep(attempt)
        raise AssertionError("unreachable")

    def search(self, query: str, limit: int) -> Iterator[dict[str, Any]]:
        """Yield core metadata records, following cursor pagination."""
        cursor = "*"
        while limit > 0:
            params: dict[str, str | int] = {
                "query": query, "format": "json", "resultType": "core",
                "pageSize": min(limit, 25), "cursorMark": cursor,
            }  # fmt: skip
            payload = self._get("search", params).json()
            records = payload["resultList"]["result"]
            yield from records[:limit]
            limit -= len(records)
            following = payload.get("nextCursorMark")
            if not records or not following or following == cursor:
                return
            cursor = following

    def full_text(self, pmcid: str) -> bytes:
        return self._get(f"{pmcid}/fullTextXML").content

    def ingest(self, record: dict[str, Any]) -> tuple[Doc, bytes]:
        xml = self.full_text(record["pmcid"])
        require_cc_by(record.get("license", ""), xml)
        return parse_jats(xml), xml
