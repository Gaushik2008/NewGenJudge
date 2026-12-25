"""Ingest a State Act that India Code publishes only as a PDF (no section records).

    uv run python scripts/ingest_state_act_pdf.py

Sections are split by the Act's own numbering: the "Arrangement of sections" gives each
section's heading, the body gives its text. The source document and its limits are recorded in
the pack; for the Tamil Nadu tenancy Act the English text on India Code is a copy prepared by
PRS Legislative Research that carries PRS's own notice that it has not been independently
verified, and the pack says so.
"""
import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, "packages")
from ngj.precedent_engine import structure

ACTS = [{
    "key": "tn-tenancy-act-2017", "pdf": "var/tn/669091-2017tn42.pdf", "source": "var/tn/669091-2017tn42.pdf.source.json",
    "title": "The Tamil Nadu Regulation of Rights and Responsibilities of Landlords and Tenants Act, 2017",
    "act_number": "42", "act_year": "2017", "territory": "Tamil Nadu",
    "verification_note": "English text as hosted on India Code: a copy prepared by PRS Legislative Research, which states that its "
                         "contents have not been independently verified. Not compared with the Tamil Nadu Government Gazette.",
}]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def main() -> None:
    lock_path = Path("legal_data/manifests/statutes.lock.json")
    lock = json.loads(lock_path.read_text())
    for act in ACTS:
        src = json.loads(Path(act["source"]).read_text())
        data = Path(act["pdf"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == src["sha256"]
        pages = [(i + 1, re.sub(r"DISCLAIMER:.*?(?=\n\d+\s+TAMIL|\Z)", "", (p.extract_text() or "").replace("IndiaCode", ""), flags=re.DOTALL))
                 for i, p in enumerate(PdfReader(act["pdf"]).pages)]
        toc = structure.paragraphs(pages)
        last_toc_page = max(p.page for p in toc)
        body_pages = [(n, t if n > last_toc_page else t[t.find(toc[-1].text[:20]) + len(toc[-1].text[:20]):] if n == last_toc_page else "")
                      for n, t in pages if n >= last_toc_page]
        body = structure.paragraphs(body_pages)
        titles = {p.number: re.sub(r"\s+", " ", re.split(r"\s+(?:CHAPTER|First Schedule)", p.text)[0]).split(". ", 1)[-1].strip(" .") for p in toc}
        if [p.number for p in toc] != [p.number for p in body]:
            raise SystemExit(f"{act['key']}: arrangement lists {len(toc)} sections but the body yields {len(body)}; not ingesting")
        handle = f"https://indiacode.gov.in/handle/{src['handle']}"
        provisions = []
        for i, p in enumerate(body):
            text = re.sub(r"[ \t]+", " ", re.sub(r"\s*\n\s*", "\n", p.text)).strip()
            text = re.split(r"\n\d{3}\s+TAMIL\s+NADU\s+GOVERNMENT\s+GAZETTE[^\n]*", text)
            text = "\n".join(t.strip() for t in text if t.strip())
            provisions.append({"number": p.number, "order": float(i + 1), "title": titles[p.number], "text": text, "source_html": text,
                               "source_fields": {"pdf_page": [str(p.page)]}, "repealed_flag": "false", "source_url": handle,
                               "source_uuid": f"{src['uuid']}#s{p.number}", "sha256": sha(text)})
        s1 = provisions[0]["text"]
        commencement = re.search(r"(It shall come into force[^.]*\.)", re.sub(r"\s+", " ", s1))
        pack = {"key": act["key"], "act_id": src["aid"], "title": act["title"], "act_number": act["act_number"], "act_year": act["act_year"],
                "enactment_date": (src["metadata"].get("dc.date.enact_date") or [None])[0],
                "commencement_source_text": (commencement.group(1) + " (Section 1; the notification itself is not in the corpus.)") if commencement else None,
                "repealed_flag": "false", "territory": act["territory"], "ministry": None, "legislative_history_html": None,
                "source_url": handle, "source_uuid": src["uuid"], "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "source_document": {"content_url": src["content_url"], "pdf_sha256": src["sha256"], "bitstream": src["bitstream"],
                                    "verification_note": act["verification_note"]},
                "provisions": provisions}
        body_json = json.dumps(pack, ensure_ascii=False, indent=1, sort_keys=True)
        Path(f"legal_data/statutes/{act['key']}.json").write_text(body_json)
        lock["packs"][act["key"]] = {"title": pack["title"], "provisions": len(provisions), "sha256": sha(body_json),
                                     "retrieved_at": pack["retrieved_at"], "source_url": handle, "territory": act["territory"],
                                     "verification_note": act["verification_note"]}
        lock_path.write_text(json.dumps(lock, indent=1, sort_keys=True))
        print(f"ok {act['key']}: {len(provisions)} sections; commencement: {pack['commencement_source_text']}")
        for n in ("1", "3", "4", "11", "21", "30", "47"):
            p = next(x for x in provisions if x["number"] == n)
            print(f"  s.{n} [{p['title']}] {len(p['text'])} chars: {re.sub(chr(10), ' / ', p['text'][:210])}")


if __name__ == "__main__":
    main()
