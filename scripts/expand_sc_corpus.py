"""Grow the Supreme Court corpus from e-SCR reports (AWS Open Data mirror), keeping only
judgments whose first pages show civil subject matter this system covers.

    uv run --with pyarrow python scripts/expand_sc_corpus.py --target 480 --years 2019 2018 2020 ...

Resumable: every report examined is recorded in var/escr/examined.json, kept or not, so a rerun
never fetches it again. Duplicate detection is by neutral citation and by PDF SHA-256.
Packs are gzip JSON (legal_data/judgments/<key>.json.gz); the lock file hashes the JSON bytes.
"""
import argparse
import gzip
import hashlib
import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, "packages")
from ngj.precedent_engine.escr import BUCKET, EscrMirror, parse_bench, pdf_pages

ROOT = Path("legal_data")
LOCK = ROOT / "manifests/judgments.lock.json"
EXAMINED = Path("var/escr/examined.json")
# Subject matter the system covers. A report is kept when its first three pages name one of these.
TOPICS = {
    "contract": r"Contract Act|Specific Relief Act|Sale of Goods Act|breach of contract|liquidated damages|earnest money|specific performance",
    "consumer": r"Consumer Protection Act|deficiency in service|unfair trade practice|consumer (forum|commission|complaint)",
    "rent_property": r"Transfer of Property Act|Rent Control|Rent Act|tenan(t|cy)|landlord|lessee|lessor|eviction|Registration Act|Stamp Act",
    "arbitration_commercial": r"Arbitration and Conciliation Act|Arbitration Act|Commercial Courts Act|Partnership Act|MSMED|Negotiable Instruments",
    "procedure_limitation": r"Code of Civil Procedure|Limitation Act|res judicata|Order [IVXL]+,? Rule|Evidence Act|Sakshya",
    "real_estate_insurance": r"Real Estate \(Regulation|RERA|insurance (policy|claim)|Insurance Act",
}
CRIMINAL = r"Penal Code|Indian Penal|Code of Criminal Procedure|Cr\.?P\.?C|murder|bail|conviction|NDPS|Prevention of Corruption|acquittal|FIR\b"
_lock = threading.Lock()


def classify(head: str) -> tuple[list[str], int]:
    topics = [t for t, pat in TOPICS.items() if re.search(pat, head, re.IGNORECASE)]
    civil = sum(len(re.findall(pat, head, re.IGNORECASE)) for pat in TOPICS.values())
    crim = len(re.findall(CRIMINAL, head, re.IGNORECASE))
    return (topics if civil >= 2 and civil > crim * 2 else []), civil - crim


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=480)
    ap.add_argument("--years", type=int, nargs="+", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--require", default="", help="keep a report only if its first five pages also match this pattern (targeted coverage, e.g. agency and guarantee)")
    args = ap.parse_args()
    mirror = EscrMirror()
    lock = json.loads(LOCK.read_text())
    examined = json.loads(EXAMINED.read_text()) if EXAMINED.exists() else {}
    have_nc = {v["neutral_citation"] for v in lock["packs"].values()}
    have_sha = {v["pdf_sha256"] for v in lock["packs"].values()}
    added = sum(1 for k in lock["packs"] if k.startswith("sc-"))

    def work(year: int, row: dict, member: str):
        nonlocal added
        local = EscrMirror()  # one HTTP client per thread
        try:
            data, where = local.pdf(year, member)
            if not data.startswith(b"%PDF"):
                return member, {"kept": False, "why": "not a pdf"}
            pages = pdf_pages(data)
        except Exception as exc:  # noqa: BLE001  one bad file must not stop the crawl
            return member, {"kept": False, "why": f"error {type(exc).__name__}"}
        topics, score = classify("\n".join(pages[:3]))
        digest = hashlib.sha256(data).hexdigest()
        if not topics or sum(len(p) for p in pages) < 4000:
            return member, {"kept": False, "why": "not in scope", "score": score}
        if args.require and len(re.findall(args.require, "\n".join(pages[:5]), re.IGNORECASE)) < 2:
            return member, {"kept": False, "why": "in scope, outside the targeted pattern", "score": score, "targeted": args.require[:40]}
        with _lock:
            if digest in have_sha or row["case_id"] in have_nc or added >= args.target:
                return member, {"kept": False, "why": "duplicate or target reached"}
            have_sha.add(digest)
            have_nc.add(row["case_id"])
            added += 1
        d, m, y = row["decision_date"].split("-")
        first_page = int(row["path"].split("_")[-2])
        bench = parse_bench("\n".join(pages[:2]))
        key = "sc-" + re.sub(r"[^a-z0-9]+", "-", row["case_id"].lower()).strip("-")
        pack = {
            "key": key, "seed_topic": None, "topics": topics,
            "title": re.sub(r"\s+", " ", row["title"]).replace(" versus ", " v. ").replace(" VERSUS ", " v. "),
            "petitioner": row["petitioner"], "respondent": row["respondent"], "citation": row["citation"],
            "neutral_citation": row["case_id"], "cnr": row["cnr"], "court": row["court"],
            "decision_date": f"{y}-{m}-{d}", "disposal_nature": row["disposal_nature"],
            "bench": bench, "bench_strength": len(bench) or None, "metadata_judge": row["judge"],
            "source": {**where, "bucket": BUCKET, "origin": "Supreme Court of India e-SCR (scr.sci.gov.in)",
                       "metadata_scraped_at": row["scraped_at"], "page_kind": "scr", "selected_by": "expand_sc_corpus topic filter" + (f", targeted: {args.require}" if args.require else "")},
            "pdf_sha256": digest, "verification_status": "mirror_sourced_official_reporter",
            "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "pages": [{"scr_page": first_page + i, "text": t} for i, t in enumerate(pages)],
        }
        body = json.dumps(pack, ensure_ascii=False, indent=1, sort_keys=True).encode()
        (ROOT / "judgments" / f"{key}.json.gz").write_bytes(gzip.compress(body, mtime=0))
        with _lock:
            lock["packs"][key] = {"title": pack["title"], "citation": pack["citation"], "neutral_citation": pack["neutral_citation"],
                                  "pages": len(pages), "chars": sum(len(t) for t in pages), "pdf_sha256": digest,
                                  "sha256": hashlib.sha256(body).hexdigest(), "retrieved_at": pack["retrieved_at"],
                                  "topics": topics, "gz": True}
        return member, {"kept": True, "key": key, "topics": topics}

    for year in args.years:
        if added >= args.target:
            break
        rows = {r["path"]: r for r in pq.read_table(f"var/escr/metadata/{year}.parquet").to_pylist()}
        offsets = mirror.offsets(year)  # cached, or one header walk
        todo = [(year, rows[m[:-7]], m) for m in offsets if m.endswith("_EN.pdf") and m[:-7] in rows and f"{year}/{m}" not in examined]
        print(f"{year}: {len(todo)} reports to examine, {added} kept so far", flush=True)
        with ThreadPoolExecutor(args.workers) as pool:
            for n, (member, result) in enumerate(pool.map(lambda t: work(*t), todo), 1):
                examined[f"{year}/{member}"] = result
                if n % 25 == 0 or n == len(todo):
                    with _lock:
                        LOCK.write_text(json.dumps(lock, indent=1, sort_keys=True))
                        EXAMINED.write_text(json.dumps(examined))
                    print(f"  {year}: {n}/{len(todo)} examined, {added} kept", flush=True)
                if added >= args.target:
                    break
        LOCK.write_text(json.dumps(lock, indent=1, sort_keys=True))
        EXAMINED.write_text(json.dumps(examined))
    print(f"done: {added} judgments added by this crawler in total")


if __name__ == "__main__":
    main()
