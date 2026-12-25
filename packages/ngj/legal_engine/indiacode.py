"""Read-only client for India Code's public DSpace REST API (https://indiacode.gov.in/server/api).

Statute text is only ever copied from this official source, never generated. The client is
deliberately slow (one request a second) and unauthenticated: it reads public records only.
"""
import time
from collections.abc import Iterator

import httpx

API = "https://indiacode.gov.in/server/api/discover/search/objects"
SITE = "https://indiacode.gov.in"
USER_AGENT = "NewGenJudge-research/0.1 (public statute ingestion; 1 req/s)"


def first(metadata: dict, key: str) -> str | None:
    values = metadata.get(key) or []
    return values[0]["value"] if values else None


class IndiaCode:
    def __init__(self, delay: float = 1.0, client: httpx.Client | None = None):
        self.delay = delay
        self.client = client or httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=60)
        self._last = 0.0

    def _get(self, params: dict) -> dict:
        wait = self.delay - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        for attempt in range(3):
            try:
                response = self.client.get(API, params=params)
                response.raise_for_status()
                self._last = time.monotonic()
                return response.json()["_embedded"]["searchResult"]
            except (httpx.HTTPError, KeyError):
                if attempt == 2:
                    raise
                time.sleep(5 * (attempt + 1))
        raise AssertionError("unreachable")

    def _items(self, params: dict) -> Iterator[dict]:
        page = 0
        while True:
            result = self._get({**params, "size": 100, "page": page})
            for obj in result.get("_embedded", {}).get("objects", []):
                yield obj["_embedded"]["indexableObject"]
            page += 1
            if page >= result["page"]["totalPages"]:
                return

    def find_acts(self, title: str) -> list[dict]:
        """Central, in-force-or-repealed ACT records whose title contains the given words."""
        items = self._items({"query": f'dc.title:"{title}"', "dsoType": "item"})
        return [i for i in items if first(i["metadata"], "dc.identifier.collection") == "ACT"]

    def sections(self, act_id: str) -> list[dict]:
        items = self._items({"f.act_id": f"{act_id},equals", "dsoType": "item"})
        sections = [i for i in items if first(i["metadata"], "dc.identifier.collection") == "SECTION"]
        return sorted(sections, key=lambda i: float(first(i["metadata"], "dc.identifier.order_number") or 0))


def handle_url(item: dict) -> str:
    return f"{SITE}/handle/{item['handle']}"
