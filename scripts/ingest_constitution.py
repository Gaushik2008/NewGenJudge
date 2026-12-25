"""Extract named Articles from the official Constitution PDF on India Code into a pack.

    uv run python scripts/ingest_constitution.py

Source: India Code item "The Constitution of India in English 2026" (handle and SHA-256 recorded
in the pack). Only the Articles listed in ARTICLES are extracted; each extract was read against
the PDF by a person before the pack was committed. Footnotes on the same PDF pages are kept
separately as page_footnotes (they may belong to neighbouring Articles). The whole Constitution is NOT in the corpus.
"""
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from pypdf import PdfReader

ARTICLES = ["13", "14", "19", "21", "32", "39A", "136", "137", "141", "142", "226", "227", "300A"]
SRC = Path("var/constitution")
_START = r"(?:\d+\[)?{n}\.\s+(?P<title>[A-Z][^—\[]{{3,200}}?)\.\s*—"
_ANY_START = re.compile(r"\n\s*(?:\d+\[)?\d+[A-Z]{0,2}\.\s+[A-Z][^—\[]{3,200}?\.\s*—")
_FOOTNOTE = re.compile(r"\n\s*_{5,}.*?(?=@@PAGE|\Z)|\n\s*(?:\d{1,2}|\*+)\.?\s+(?:Subs\.|Ins\.|Added|The words|The word|Cl\.|Art\.|Rep\.|Omitted|"
                       r"Explanation|Proviso|Sub-clause|Certain words|Now |See |In its application|\*\*\*|Original|Renumbered).*?(?=@@PAGE|\Z)", re.DOTALL)
_HEADER = re.compile(r"@@PAGE\d+@@\s*(?:\d+\s+)?(?:THE CONSTITUTION OF\s+INDIA)?\s*(?:\(Part [^)]*\))?[ \t]*(?:\d+[ \t]*\n)?", re.DOTALL)


def main() -> None:
    source = json.loads((SRC / "source.json").read_text())
    data = (SRC / "constitution.pdf").read_bytes()
    assert hashlib.sha256(data).hexdigest() == source["sha256"]
    pages = [(p.extract_text() or "") for p in PdfReader(SRC / "constitution.pdf").pages]
    full = "".join(f"\n@@PAGE{i + 1}@@\n{t}" for i, t in enumerate(pages))
    provisions = []
    for n in ARTICLES:
        m = re.search(r"\n\s*" + _START.format(n=re.escape(n)), full)
        if not m:
            raise SystemExit(f"Article {n} not found")
        page = int(re.findall(r"@@PAGE(\d+)@@", full[: m.start()])[-1])
        chunk = full[m.start(): m.start() + 12000]
        notes = [re.sub(r"\s+", " ", x).replace("IndiaCode", "").strip(" _") for x in _FOOTNOTE.findall(chunk)]
        # Clean first, then look for the next Article: page headers such as "(Part III.—Fundamental Rights)"
        # and footnotes would otherwise be mistaken for an Article heading.
        clean = _HEADER.sub("\n", _FOOTNOTE.sub("\n", chunk)).replace("IndiaCode", "")
        end = _ANY_START.search(clean, 20)
        body = clean[: end.start()] if end else clean
        notes = notes[: 1 + chunk[: len(body) + 2000].count("@@PAGE")] if end else notes
        lines = re.sub(r"[ \t]+", " ", re.sub(r"\s*\n\s*", "\n", body)).strip().split("\n")
        while lines and not re.search(r"[.\]*;:]$", lines[-1]):  # trailing Part/chapter headings belong to what follows
            lines.pop()
        body = "\n".join(lines)
        body = re.split(r"\n\d{0,2}\[?\d+[A-Z]\.\s*\[", body)[0].strip()  # an omitted Article's marker that follows
        provisions.append({"number": n, "title": re.sub(r"\s+", " ", m.group("title")).strip(), "text": body,
                           "page_footnotes": [x for x in notes if x], "pdf_page": page,
                           "sha256": hashlib.sha256(body.encode()).hexdigest()})
    pack = {"key": "constitution-of-india", "title": "The Constitution of India", "scope": "Selected Articles only",
            "source": {"publisher": "India Code (Government of India)", "item": source["name"],
                       "handle_url": f"https://indiacode.gov.in/handle/{source['handle']}",
                       "content_url": source["content_url"], "pdf_sha256": source["sha256"], "pdf_pages": len(pages)},
            "extraction": "pypdf text of the official PDF; Article located by number and heading; page headers and footnotes removed "
                          "from the text and footnotes kept as amendment_notes; each extract read against the PDF before commit",
            "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"), "provisions": provisions}
    Path("legal_data/constitution").mkdir(parents=True, exist_ok=True)
    body = json.dumps(pack, ensure_ascii=False, indent=1)
    Path("legal_data/constitution/selected-articles.json").write_text(body)
    Path("legal_data/manifests/constitution.lock.json").write_text(json.dumps({
        "sha256": hashlib.sha256(body.encode()).hexdigest(), "articles": ARTICLES, "pdf_sha256": source["sha256"],
        "handle_url": pack["source"]["handle_url"], "retrieved_at": pack["retrieved_at"]}, indent=1))
    for p in provisions:
        print(f"=== Art. {p['number']} | {p['title']} | pdf p.{p['pdf_page']} | {len(p['text'])} chars")


if __name__ == "__main__":
    main()
