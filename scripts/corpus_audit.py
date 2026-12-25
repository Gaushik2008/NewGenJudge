"""Audit the committed legal corpus and write docs/CORPUS_AUDIT.md.

    uv run python scripts/corpus_audit.py            # offline checks
    uv run python scripts/corpus_audit.py --live 60  # also re-fetch 60 random sections from India Code and compare

Counts are of what is in the repository. Nothing is estimated.
"""
import hashlib
import json
import random
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import httpx

sys.path.insert(0, "packages")
from ngj.legal_engine.citations import SCR_PATTERN

ROOT = Path("legal_data")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def main() -> None:
    live = int(sys.argv[sys.argv.index("--live") + 1]) if "--live" in sys.argv else 0
    s_lock = json.loads((ROOT / "manifests/statutes.lock.json").read_text())["packs"]
    j_lock = json.loads((ROOT / "manifests/judgments.lock.json").read_text())["packs"]
    acts, provisions, bad = [], [], []
    for key, meta in s_lock.items():
        body = (ROOT / "statutes" / f"{key}.json").read_text()
        if sha(body) != meta["sha256"]:
            bad.append(f"statute pack {key} does not match its lock entry")
        pack = json.loads(body)
        acts.append(pack)
        for p in pack["provisions"]:
            if sha(p["source_html"]) != p["sha256"]:
                bad.append(f"{key} s.{p['number']} text does not match its checksum")
            provisions.append((key, p))
    judgments = []
    for key, meta in j_lock.items():
        body = (ROOT / "judgments" / f"{key}.json").read_text()
        if sha(body) != meta["sha256"]:
            bad.append(f"judgment pack {key} does not match its lock entry")
        judgments.append(json.loads(body))
    c_path = ROOT / "constitution/selected-articles.json"
    const = [p["number"] for p in json.loads(c_path.read_text())["provisions"]] if c_path.exists() else []
    if c_path.exists() and sha(c_path.read_text()) != json.loads((ROOT / "manifests/constitution.lock.json").read_text())["sha256"]:
        bad.append("constitution pack does not match its lock entry")
    pages = sum(len(j["pages"]) for j in judgments)
    edges = sum(len({m.group(0) for pg in j["pages"] for m in SCR_PATTERN.finditer(pg["text"])}) for j in judgments)
    courts = Counter(j["court"] for j in judgments)
    statuses = Counter(j["verification_status"] for j in judgments)
    benches = Counter(j["bench_strength"] or "unknown" for j in judgments)
    hosts = Counter(p["source_url"].split("/")[2] for _, p in provisions)
    treatments = ROOT / "manifests/treatments.json"
    reviewed = len(json.loads(treatments.read_text())["treatments"]) if treatments.exists() else 0
    replay = sorted(p.stem for p in (ROOT / "replay").glob("*.json"))
    live_rows = []
    if live:
        rng = random.Random(20261225)
        client = httpx.Client(headers={"User-Agent": "NewGenJudge-research/0.1 (corpus audit; 1 req/s)"}, timeout=60)
        for key, p in rng.sample(provisions, live):
            try:
                r = client.get(f"https://indiacode.gov.in/server/api/core/items/{p['source_uuid']}")
                r.raise_for_status()
                now_html = (r.json()["metadata"].get("dc.identifier.section_page_note") or [{"value": ""}])[0]["value"]
                live_rows.append((key, p["number"], "identical" if sha(now_html) == p["sha256"] else "CHANGED AT SOURCE"))
            except (httpx.HTTPError, KeyError, ValueError) as exc:
                live_rows.append((key, p["number"], f"could not fetch ({type(exc).__name__})"))
            time.sleep(1)
    out = [
        "# Legal corpus audit", "",
        f"Written by `scripts/corpus_audit.py` on {datetime.now(UTC).date().isoformat()}. Counts are of the files in this repository.", "",
        "| Item | Count |", "|---|---:|",
        f"| Constitutional provisions (Articles extracted from the official PDF and read against it) | {len(const)} ({', '.join(const)}) |",
        f"| Acts | {len(acts)} |", f"| Statutory provisions (sections) | {len(provisions)} |",
        f"| Provisions with empty text at source (repealed or omitted) | {sum(1 for _, p in provisions if not p['text'])} |",
        f"| Judgments | {len(judgments)} |",
        f"| Supreme Court judgments | {sum(v for k, v in courts.items() if 'Supreme Court' in k)} |",
        "| High Court judgments | 0 |", "| Consumer commission decisions | 0 |", "| Tribunal and civil court decisions | 0 |",
        f"| Judgment pages with SCR page pinpoints (page-level citations) | {pages} |",
        "| Paragraph-level citations | 0 (reports are stored by page, not paragraph) |",
        f"| Citation-graph mentions (distinct SCR citations found in the reports) | {edges} |",
        f"| Judgments with subsequent treatment reviewed by a lawyer | {reviewed} of {len(judgments)} |",
        f"| Unverified legal records | {sum(v for k, v in statuses.items() if not k.startswith('official_text'))} |",
        f"| Historical replay packets | {len(replay)} ({', '.join(replay)}) |", "",
        "## Integrity", "",
        (f"All {len(s_lock)} statute packs, {len(provisions)} provision checksums and {len(j_lock)} judgment packs match their lock files."
         if not bad else "**Integrity failures:**\n" + "\n".join(f"- {b}" for b in bad)), "",
        "## Sources", "",
        f"- Statute provisions by source host: {dict(hosts)} (India Code, Government of India).",
        f"- Judgments by court: {dict(courts)}.",
        (f"- Judgment verification status: {dict(statuses)}. `official_text_via_mirror` means the Supreme Court's own e-SCR PDF and "
        "metadata, obtained through the AWS Open Data mirror; the PDFs were not re-fetched from sci.gov.in, whose search is CAPTCHA-protected."),
        f"- Bench strength read from the report: {dict(benches)}.", "",
        "## Acts", "", "| Key | Title | Sections | Commencement as published | Retrieved |", "|---|---|---:|---|---|"]
    out += [f"| {a['key']} | {a['title']} | {len(a['provisions'])} | {(a['commencement_source_text'] or 'not published')[:60]} | {a['retrieved_at'][:10]} |"
            for a in sorted(acts, key=lambda a: a["key"])]
    out += ["", "## Judgments", "", "| Key | Citation | Neutral citation | Decided | Bench | Pages |", "|---|---|---|---|---:|---:|"]
    out += [f"| {j['key']} | {j['citation']} | {j['neutral_citation']} | {j['decision_date']} | {j['bench_strength'] or 'unknown'} | {len(j['pages'])} |"
            for j in sorted(judgments, key=lambda j: j["decision_date"])]
    if live:
        same = sum(1 for r in live_rows if r[2] == "identical")
        out += ["", "## Live re-check against India Code", "",
                (f"{live} randomly chosen sections (fixed seed) were fetched again from India Code and compared by SHA-256: "
                f"**{same} identical**, {sum(1 for r in live_rows if r[2].startswith('CHANGED'))} changed at source, "
                f"{sum(1 for r in live_rows if r[2].startswith('could'))} could not be fetched.")]
        out += [f"- {k} s.{n}: {status}" for k, n, status in live_rows if status != "identical"]
    out += ["", "## What is absent", "",
            ("- The Constitution of India (so Article 141 and the other Articles are not quotable from the corpus; the precedent "
            "hierarchy rule is implemented in code and attributed to Article 141 without quoting it)."),
            "- Indian Evidence Act 1872, State laws, Schedules, Orders and Rules, rules under any Act.",
            "- Per-section amendment history (historical versions of amended sections).",
            "- Any court below the Supreme Court; any decision after the latest seed judgment that treats these cases.", ""]
    Path("docs/CORPUS_AUDIT.md").write_text("\n".join(out))
    print("\n".join(out[4:22]))
    print("integrity failures:", len(bad), "| live:", Counter(r[2].split(" (")[0] for r in live_rows))


if __name__ == "__main__":
    main()
