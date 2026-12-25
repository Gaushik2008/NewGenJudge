"""Fetch the judgments pinned in legal_data/manifests/judgment_sources.json and write one text
pack each to legal_data/judgments/, plus a lock file. PDFs themselves are not committed.

    uv run --with pyarrow python scripts/ingest_judgments.py

Yearly metadata is expected under var/escr/metadata/<year>.parquet (see docs/LEGAL_DATA_SOURCES.md).
"""
import glob
import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, "packages")
from ngj.precedent_engine.escr import BUCKET, EscrMirror, parse_bench, pdf_pages

ROOT = Path("legal_data")
LOCK = ROOT / "manifests/judgments.lock.json"


def metadata_by_path() -> dict[str, dict]:
    rows = {}
    for f in sorted(glob.glob("var/escr/metadata/*.parquet")):
        for r in pq.read_table(f).to_pylist():
            r.pop("raw_html", None)
            rows.setdefault(r["path"], []).append({**r, "partition": int(Path(f).stem)})
    return rows


def main() -> None:
    mirror, meta = EscrMirror(), metadata_by_path()
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {"packs": {}}
    for entry in json.loads((ROOT / "manifests/judgment_sources.json").read_text())["judgments"]:
        out = ROOT / "judgments" / f"{entry['key']}.json"
        if out.exists() and "--refresh" not in sys.argv:
            continue
        rows = meta.get(entry["path"], [])
        if not rows or rows[0]["case_id"] != entry["case_id"]:
            print(f"FAILED {entry['key']}: metadata does not show {entry['case_id']} at {entry['path']}")
            continue
        member = f"{entry['path']}_EN.pdf"
        year = next((r["partition"] for r in rows if member in mirror.listed_files(r["partition"])), None)
        if year is None:
            print(f"FAILED {entry['key']}: {member} not listed in any year archive")
            continue
        data, where = mirror.pdf(year, member)
        if not data.startswith(b"%PDF"):
            print(f"FAILED {entry['key']}: fetched bytes are not a PDF")
            continue
        pages = pdf_pages(data)
        r = rows[0]
        d, m, y = r["decision_date"].split("-")
        first_page = int(entry["path"].split("_")[-2])
        bench = parse_bench("\n".join(pages[:2]))
        pack = {
            "key": entry["key"], "seed_topic": entry.get("seed_topic"),
            "title": re.sub(r"\s+", " ", r["title"]).replace(" versus ", " v. ").replace(" VERSUS ", " v. "),
            "petitioner": r["petitioner"], "respondent": r["respondent"],
            "citation": r["citation"], "neutral_citation": r["case_id"], "cnr": r["cnr"],
            "court": r["court"], "decision_date": f"{y}-{m}-{d}", "disposal_nature": r["disposal_nature"],
            "bench": bench, "bench_strength": len(bench) or None, "metadata_judge": r["judge"],
            "source": {**where, "bucket": BUCKET, "origin": "Supreme Court of India e-SCR (scr.sci.gov.in)",
                       "metadata_scraped_at": r["scraped_at"]},
            "pdf_sha256": hashlib.sha256(data).hexdigest(),
            # Verified = official reporter PDF + matching official metadata, via the mirror.
            # Not re-fetched from sci.gov.in directly (its search is CAPTCHA-protected).
            "verification_status": "official_text_via_mirror",
            "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "pages": [{"scr_page": first_page + i, "text": t} for i, t in enumerate(pages)],
        }
        body = json.dumps(pack, ensure_ascii=False, indent=1, sort_keys=True)
        out.write_text(body)
        lock["packs"][entry["key"]] = {
            "title": pack["title"], "citation": pack["citation"], "neutral_citation": pack["neutral_citation"],
            "pages": len(pages), "chars": sum(len(t) for t in pages), "pdf_sha256": pack["pdf_sha256"],
            "sha256": hashlib.sha256(body.encode()).hexdigest(), "retrieved_at": pack["retrieved_at"],
        }
        LOCK.write_text(json.dumps(lock, indent=1, sort_keys=True))
        print(f"ok {entry['key']}: {len(pages)} pages, {lock['packs'][entry['key']]['chars']} chars, bench={bench}")


if __name__ == "__main__":
    main()
