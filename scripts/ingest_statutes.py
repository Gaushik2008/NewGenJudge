"""Fetch the Acts pinned in legal_data/manifests/statute_sources.json from India Code and write
one pack per Act to legal_data/statutes/, plus a lock file of checksums.

    uv run python scripts/ingest_statutes.py            # only packs not yet present
    uv run python scripts/ingest_statutes.py --refresh  # refetch everything
"""
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, "packages")
from ngj.legal_engine.indiacode import IndiaCode, first, handle_url
from ngj.legal_engine.text import html_to_text

ROOT = Path("legal_data")
SOURCES = ROOT / "manifests/statute_sources.json"
LOCK = ROOT / "manifests/statutes.lock.json"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def build_pack(ic: IndiaCode, key: str, act_id: str) -> dict:
    acts = [a for a in ic._items({"f.act_id": f"{act_id},equals", "dsoType": "item"})]
    act = next(a for a in acts if first(a["metadata"], "dc.identifier.collection") == "ACT")
    m = act["metadata"]
    provisions = []
    for item in ic.sections(act_id):
        sm = item["metadata"]
        html = first(sm, "dc.identifier.section_page_note") or ""
        provisions.append({
            "number": first(sm, "dc.identifier.section_number"),
            "order": float(first(sm, "dc.identifier.order_number") or 0),
            "title": item["name"],
            "source_html": html,
            "text": html_to_text(html),
            # every other section-level field the source publishes (footnotes carry amendment notes)
            "source_fields": {k: [v["value"] for v in vs] for k, vs in sm.items()
                              if ("section_" in k or "footnote" in k) and k != "dc.identifier.section_page_note"},
            "repealed_flag": first(sm, "dc.identifier.repealed"),
            "source_url": handle_url(item),
            "source_uuid": item["uuid"],
            "sha256": sha(html),
        })
    return {
        "key": key,
        "act_id": act_id,
        "title": act["name"],
        "act_number": first(m, "dc.identifier.act_number"),
        "act_year": first(m, "dc.date.act_year"),
        "enactment_date": first(m, "dc.date.enact_date"),
        # free text at source ("01-03-1964", "24th July, 2020.-- S. 2 ..."); kept verbatim, never guessed
        "commencement_source_text": first(m, "dc.date.enforcement_date"),
        "repealed_flag": first(m, "dc.identifier.repealed"),
        "territory": first(m, "dc.identifier.state_name"),
        "ministry": first(m, "dc.identifier.ministry_name"),
        "legislative_history_html": first(m, "dc.legislation.history"),
        "source_url": handle_url(act),
        "source_uuid": act["uuid"],
        "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "provisions": provisions,
    }


def main() -> None:
    refresh = "--refresh" in sys.argv
    ic = IndiaCode()
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {"packs": {}}
    for entry in json.loads(SOURCES.read_text())["acts"]:
        path = ROOT / "statutes" / f"{entry['key']}.json"
        if path.exists() and not refresh:
            continue
        try:
            pack = build_pack(ic, entry["key"], entry["act_id"])
        except Exception as exc:  # noqa: BLE001  one failed Act must not lose the others; rerun picks it up
            print(f"FAILED {entry['key']}: {exc!r}")
            continue
        if not pack["provisions"]:
            print(f"FAILED {entry['key']}: source returned no sections")
            continue
        body = json.dumps(pack, ensure_ascii=False, indent=1, sort_keys=True)
        path.write_text(body)
        lock["packs"][entry["key"]] = {
            "title": pack["title"], "provisions": len(pack["provisions"]),
            "sha256": sha(body), "retrieved_at": pack["retrieved_at"], "source_url": pack["source_url"],
        }
        LOCK.write_text(json.dumps(lock, indent=1, sort_keys=True))
        print(f"ok {entry['key']}: {len(pack['provisions'])} provisions")


if __name__ == "__main__":
    main()
