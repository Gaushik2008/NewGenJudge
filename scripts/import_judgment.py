"""Import one judgment from an official PDF you hold (for courts whose sites cannot be automated,
such as the consumer commissions).

    uv run python scripts/import_judgment.py --pdf order.pdf --court "National Consumer Disputes Redressal Commission" \\
        --title "X v. Y" --decided 2022-03-14 --case-number "CC/123/2019" --obtained-from "https://ncdrc.nic.in/ (downloaded by hand)"

The judgment is recorded as `manual_import_unreviewed`: it is searchable and citable but is
treated as *unverified* authority until a reviewer compares it with the court's copy and records
that in the reviewer workspace. The importer's statement of where the file came from is stored
as given; it is not checked.
"""
import argparse
import gzip
import hashlib
import json
import re
import sys
from datetime import UTC, date, datetime
from pathlib import Path

sys.path.insert(0, "packages")
from ngj.precedent_engine.escr import pdf_pages

ROOT = Path("legal_data")


def import_pdf(data: bytes, *, court: str, title: str, decided: str, case_number: str, obtained_from: str, root: Path = ROOT) -> str:
    if not data.startswith(b"%PDF"):
        raise ValueError("not a PDF")
    date.fromisoformat(decided)
    pages = pdf_pages(data)
    if sum(len(p) for p in pages) < 500:
        raise ValueError("no readable text in this PDF (a scan?); not imported")
    digest = hashlib.sha256(data).hexdigest()
    lock_path = root / "manifests/judgments-manual.lock.json"
    lock = json.loads(lock_path.read_text()) if lock_path.exists() else {"packs": {}}
    all_hashes = {v["pdf_sha256"] for f in (root / "manifests").glob("judgments*.lock.json") for v in json.loads(f.read_text())["packs"].values()}
    if digest in all_hashes:
        raise ValueError("this PDF is already in the corpus")
    key = "manual-" + re.sub(r"[^a-z0-9]+", "-", f"{case_number}-{decided}".lower()).strip("-")
    left, _, right = title.partition(" v. ")
    pack = {"key": key, "seed_topic": None, "title": title, "petitioner": left or None, "respondent": right or None, "citation": None,
            "neutral_citation": None, "cnr": None, "court": court, "decision_date": decided, "disposal_nature": None, "bench": [],
            "bench_strength": None, "metadata_judge": None, "case_number": case_number,
            "source": {"origin": f"Manual import. Importer states it was obtained from: {obtained_from}", "page_kind": "pdf"},
            "pdf_sha256": digest, "verification_status": "manual_import_unreviewed",
            "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "pages": [{"scr_page": i, "text": t} for i, t in enumerate(pages, 1)]}
    body = json.dumps(pack, ensure_ascii=False, indent=1, sort_keys=True).encode()
    (root / "judgments").mkdir(parents=True, exist_ok=True)
    (root / "judgments" / f"{key}.json.gz").write_bytes(gzip.compress(body, mtime=0))
    lock["packs"][key] = {"title": title, "citation": None, "neutral_citation": None, "court": court, "pages": len(pages),
                          "chars": sum(len(t) for t in pages), "pdf_sha256": digest, "sha256": hashlib.sha256(body).hexdigest(),
                          "retrieved_at": pack["retrieved_at"], "gz": True}
    lock_path.write_text(json.dumps(lock, indent=1, sort_keys=True))
    return key


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for name in ("pdf", "court", "title", "decided", "case-number", "obtained-from"):
        ap.add_argument(f"--{name}", required=True)
    a = ap.parse_args()
    print("imported as", import_pdf(Path(a.pdf).read_bytes(), court=a.court, title=a.title, decided=a.decided,
                                    case_number=a.case_number, obtained_from=a.obtained_from),
          "- unverified until a reviewer confirms it; run scripts/load_legal_data.py to load it")
