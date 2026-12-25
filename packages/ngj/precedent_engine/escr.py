"""Fetch individual Supreme Court judgments from the AWS Open Data mirror of the Court's e-SCR
portal (bucket `indian-supreme-court-judgments`, public, no credentials).

The mirror stores one ~500 MB tar of PDFs per year. We read only the 512-byte tar headers with
HTTP range requests to find a file, then fetch just that file.
"""
import io
import json
import re
from pathlib import Path

import httpx
from pypdf import PdfReader

BUCKET = "https://indian-supreme-court-judgments.s3.amazonaws.com"
CACHE = Path("var/escr")


class EscrMirror:
    def __init__(self, client: httpx.Client | None = None):
        self.client = client or httpx.Client(timeout=120, headers={"User-Agent": "NewGenJudge-research/0.1"})

    def _range(self, url: str, start: int, length: int) -> bytes:
        r = self.client.get(url, headers={"Range": f"bytes={start}-{start + length - 1}"})
        r.raise_for_status()
        return r.content

    def listed_files(self, year: int) -> set[str]:
        path = CACHE / "listing" / f"{year}.json"
        if not path.exists():
            r = self.client.get(f"{BUCKET}/data/tar/year={year}/english/english.index.json")
            r.raise_for_status()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(r.text)
        return {f for part in json.loads(path.read_text())["parts"] for f in part["files"]}

    def offsets(self, year: int) -> dict[str, list[int]]:
        """{member name: [data offset, size]} for a year's tar, walked once and cached."""
        path = CACHE / "offsets" / f"{year}.json"
        if path.exists():
            return json.loads(path.read_text())
        url = f"{BUCKET}/data/tar/year={year}/english/english.tar"
        found, pos = {}, 0
        while True:
            header = self._range(url, pos, 512)
            if len(header) < 512 or header.strip(b"\0") == b"":
                break
            name = header[:100].split(b"\0", 1)[0].decode()
            size = int(header[124:136].strip(b"\0 ") or b"0", 8)
            found[name.split("/")[-1]] = [pos + 512, size]
            pos += 512 + (size + 511) // 512 * 512
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(found))
        return found

    def pdf(self, year: int, member: str) -> tuple[bytes, dict]:
        start, size = self.offsets(year)[member]
        url = f"{BUCKET}/data/tar/year={year}/english/english.tar"
        return self._range(url, start, size), {"mirror_url": url, "tar_member": member, "offset": start, "size": size}


def pdf_pages(data: bytes) -> list[str]:
    return [(page.extract_text() or "").strip() for page in PdfReader(io.BytesIO(data)).pages]


_BENCH = re.compile(r"\[\s*([A-Z][A-Za-z .,'\-\n]+?),?\s*(?:C\.\s?J\.(?:\s?I\.)?|JJ\.|J\.)\s*(?:AND[^\]]*)?\]")


def parse_bench(first_pages: str) -> list[str]:
    """Judges from the reporter's coram line, e.g. '[A.K. SIKRI AND R.F. NARIMAN, JJ.]'.
    Returns [] when no coram line is recognised; callers must treat that as unknown."""
    m = re.search(r"\[([^\[\]]{5,400}?(?:JJ\.|J\.|C\.\s?J\.\s?I?\.?))\s*\]", first_pages)
    if not m:
        return []
    body = re.sub(r"\s+", " ", m.group(1))
    body = re.sub(r",?\s*(?:C\.\s?J\.\s?I\.|C\.\s?J\.|JJ\.|J\.)", ",", body)
    names = [n.strip(" ,.") for n in re.split(r",|\bAND\b|\band\b", body)]
    return [n for n in names if len(n) > 2 and not n.isdigit()]
