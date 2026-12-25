"""Ingest civil judgments of a High Court from the AWS Open Data mirror of eCourts
(bucket `indian-high-court-judgments`, public, no credentials).

    uv run --with pyarrow python scripts/ingest_high_court.py --court 33_10 --bench hc_cis_mas --year 2019 --target 120

A year's archive is several GB. The index lists the PDFs in archive order, so a file's position
is estimated from its rank and corrected by reading tar headers near the estimate: a handful of
small range requests per judgment, never the whole archive.

Selection: civil case types only (second appeals, appeal suits, civil revisions, original-side
appeals, civil suits), disposed on merits, whose text shows subject matter this system covers.
Status recorded: `mirror_sourced_court_copy` (the court's own PDF as mirrored; no reporter
citation; not compared with the court's site).
"""
import argparse
import gzip
import hashlib
import io
import json
import random
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pyarrow.parquet as pq

sys.path.insert(0, "packages")
from ngj.precedent_engine.escr import pdf_pages

BUCKET = "https://indian-high-court-judgments.s3.amazonaws.com"
ROOT = Path("legal_data")
LOCK = ROOT / "manifests/judgments-hc.lock.json"
COURTS = {"33_10": ("Madras High Court", "mhc")}
CIVIL_TYPES = r"^(SA|AS|CRP|OSA|CS|CMSA|TOS|AS\(MD\)|SA\(MD\)|CRP\(MD\)|CRP\(NPD\)|CRP\(PD\))\b"
TOPICS = (r"specific performance|sale agreement|agreement of sale|breach of contract|recovery of money|promissory note|"
          r"lease|tenan(t|cy)|landlord|rent control|eviction|fair rent|security deposit|advance amount|"
          r"Contract Act|Specific Relief|Transfer of Property|Consumer|Sale of Goods|Limitation Act|"
          r"injunction|declaration of title|mortgage|partnership|arbitrat")
SKIP_DISPOSAL = r"NON.?PROSECUTION|WITHDRAWN|DEFAULT|NOT PRESSED|INFRUCTUOUS|TRANSFERRED|ABATED"


class Archive:
    def __init__(self, year: int, court: str, bench: str):
        self.client = httpx.Client(timeout=120, headers={"User-Agent": "NewGenJudge-research/0.1"})
        base = f"{BUCKET}/data/tar/year={year}/court={court}/bench={bench}"
        self.url = f"{base}/data.tar"
        cache = Path(f"var/hc/index-{court}-{bench}-{year}.json")
        if not cache.exists():
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(self.client.get(f"{base}/data.index.json").text)
        part = next(p for p in json.loads(cache.read_text())["parts"] if p["name"] == "data.tar")
        self.names, self.size = part["files"], part["size"]
        self.rank = {n: i for i, n in enumerate(self.names)}
        self.avg = self.size / len(self.names)
        self.requests = 0

    def _range(self, start: int, length: int) -> bytes:
        self.requests += 1
        r = self.client.get(self.url, headers={"Range": f"bytes={start}-{min(start + length, self.size) - 1}"})
        r.raise_for_status()
        return r.content

    @staticmethod
    def _header(block: bytes) -> tuple[str, int] | None:
        if len(block) < 512 or block[257:262] != b"ustar":
            return None
        try:
            stored = int(block[148:156].strip(b"\0 ") or b"0", 8)
            if sum(block[:148]) + 32 * 8 + sum(block[156:512]) != stored:
                return None
            return block[:100].split(b"\0", 1)[0].decode().split("/")[-1], int(block[124:136].strip(b"\0 ") or b"0", 8)
        except ValueError:
            return None

    def locate(self, name: str) -> tuple[int, int]:
        """(data offset, size) of a member."""
        want = self.rank[name]
        guess = int(self.avg * want) // 512 * 512
        for _ in range(40):
            guess = max(0, min(guess, self.size - 1024)) // 512 * 512
            chunk = self._range(guess, 384 * 1024)
            pos, found = 0, None
            while pos + 512 <= len(chunk):
                h = self._header(chunk[pos:pos + 512])
                if h and h[0] in self.rank:
                    found = (guess + pos, *h)
                    break
                pos += 512
            if found is None:
                guess += 384 * 1024
                continue
            off, member, size = found
            delta = want - self.rank[member]
            if delta == 0:
                return off + 512, size
            if 0 < delta <= 40:  # close: walk the headers forward
                for _ in range(delta):
                    off += 512 + (size + 511) // 512 * 512
                    h = self._header(self._range(off, 512))
                    if h is None:
                        break
                    member, size = h
                if h and member == name:
                    return off + 512, size
            guess = off + int(delta * self.avg) - (192 * 1024 if delta < 0 else 0)
        raise LookupError(f"could not locate {name}")

    def pdf(self, name: str) -> tuple[bytes, dict]:
        off, size = self.locate(name)
        return self._range(off, size), {"mirror_url": self.url, "tar_member": name, "offset": off, "size": size}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--court", default="33_10")
    ap.add_argument("--bench", default="hc_cis_mas")
    ap.add_argument("--year", type=int, default=2019)
    ap.add_argument("--target", type=int, default=120)
    ap.add_argument("--max-fetch", type=int, default=600)
    args = ap.parse_args()
    court_name, prefix = COURTS[args.court]
    meta_path = Path(f"var/hc/meta-{args.court}-{args.bench}-{args.year}.parquet")
    if not meta_path.exists():
        url = f"{BUCKET}/metadata/parquet/year={args.year}/court={args.court}/bench={args.bench}/metadata.parquet"
        meta_path.write_bytes(httpx.get(url, timeout=300).content)
    archive = Archive(args.year, args.court, args.bench)
    rows = []
    for r in pq.read_table(meta_path).to_pylist():
        name = (r.get("pdf_link") or "").split("/")[-1]
        title = (r.get("title") or "").strip()
        if name in archive.rank and re.match(CIVIL_TYPES, title.replace(" ", ""), re.IGNORECASE) and not re.search(SKIP_DISPOSAL, r.get("disposal_nature") or "", re.IGNORECASE):
            rows.append((name, r))
    random.Random(20261225).shuffle(rows)
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {"packs": {}}
    seen_sha = {v["pdf_sha256"] for v in lock["packs"].values()}
    kept = sum(1 for k in lock["packs"] if k.startswith(prefix))
    print(f"{len(rows)} civil candidates in {court_name} {args.year}/{args.bench}; {kept} already kept", flush=True)
    examined = 0
    for name, r in rows:
        if kept >= args.target or examined >= args.max_fetch:
            break
        key = f"{prefix}-{r['cnr'].lower()}-{str(r['decision_date'])[:10]}"
        if key in lock["packs"]:
            continue
        examined += 1
        try:
            data, where = archive.pdf(name)
            if not data.startswith(b"%PDF"):
                continue
            pages = pdf_pages(io.BytesIO(data).getvalue())
        except Exception as exc:  # noqa: BLE001  one bad file must not stop the run
            print(f"  skip {name}: {type(exc).__name__}", flush=True)
            continue
        text = "\n".join(pages)
        digest = hashlib.sha256(data).hexdigest()
        if len(text) < 6000 or len(re.findall(TOPICS, text, re.IGNORECASE)) < 4 or digest in seen_sha:
            continue
        seen_sha.add(digest)
        case_no, _, parties = r["title"].partition(" of ")
        judges = [j.strip() for j in re.split(r",| AND ", re.sub(r"HON'?OURABLE|HON'BLE|MR\.?|MRS\.?|MS\.?|DR\.?|JUSTICE|THE", "", r.get("judge") or "", flags=re.IGNORECASE)) if len(j.strip()) > 3]
        pack = {
            "key": key, "seed_topic": None, "title": f"{parties.strip()} ({case_no.strip()})", "petitioner": None, "respondent": None,
            "citation": None, "neutral_citation": None, "cnr": r["cnr"], "court": court_name,
            "decision_date": str(r["decision_date"])[:10], "disposal_nature": r.get("disposal_nature"),
            "bench": judges, "bench_strength": len(judges) or None, "metadata_judge": r.get("judge"), "case_number": case_no.strip(),
            "source": {**where, "bucket": BUCKET, "origin": f"{court_name} via eCourts (judgments.ecourts.gov.in)",
                       "page_kind": "pdf", "selected_by": "ingest_high_court civil-type and topic filter"},
            "pdf_sha256": digest, "verification_status": "mirror_sourced_court_copy",
            "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "pages": [{"scr_page": i, "text": t} for i, t in enumerate(pages, 1)],
        }
        body = json.dumps(pack, ensure_ascii=False, indent=1, sort_keys=True).encode()
        (ROOT / "judgments" / f"{key}.json.gz").write_bytes(gzip.compress(body, mtime=0))
        lock["packs"][key] = {"title": pack["title"], "citation": None, "neutral_citation": None, "cnr": r["cnr"], "court": court_name,
                              "pages": len(pages), "chars": len(text), "pdf_sha256": digest,
                              "sha256": hashlib.sha256(body).hexdigest(), "retrieved_at": pack["retrieved_at"], "gz": True}
        kept += 1
        LOCK.write_text(json.dumps(lock, indent=1, sort_keys=True))
        if kept % 10 == 0:
            print(f"  kept {kept} after examining {examined} ({archive.requests} requests)", flush=True)
    print(f"done: {kept} {court_name} judgments in the corpus; examined {examined}; {archive.requests} range requests")


if __name__ == "__main__":
    main()
