"""Load the committed statute packs into the database, refusing any pack whose bytes do not
match the lock file (so a hand-edited pack cannot silently become 'verified' law)."""
import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.legal_engine.models import Act, Provision

LEGAL_DATA = Path(__file__).resolve().parents[3] / "legal_data"


class PackIntegrityError(Exception):
    pass


def _footnotes(p: dict) -> list[str]:
    return p.get("source_fields", {}).get("dc.identifier.section_footnote", [])


def parse_plain_date(text: str | None) -> date | None:
    """A date only when the whole string is one unambiguous date; anything else is None."""
    if not text:
        return None
    text = text.strip()
    if m := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text):
        y, mo, d = map(int, m.groups())
    elif m := re.fullmatch(r"(\d{1,2})-(\d{1,2})-(\d{4})", text):
        d, mo, y = map(int, m.groups())
    else:
        return None
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def load_packs(session: Session, root: Path = LEGAL_DATA) -> int:
    from ngj.legal_engine.amendments import parse_footnotes  # local: amendments imports this module
    from ngj.legal_engine.text import html_to_text
    lock = json.loads((root / "manifests/statutes.lock.json").read_text())["packs"]
    loaded = 0
    for key, meta in lock.items():
        body = (root / "statutes" / f"{key}.json").read_text()
        digest = hashlib.sha256(body.encode()).hexdigest()
        if digest != meta["sha256"]:
            raise PackIntegrityError(f"{key}: pack does not match lock file")
        existing = session.scalar(select(Act).where(Act.key == key))
        if existing and existing.pack_sha256 == digest:
            continue
        if existing:
            session.delete(existing)
            session.flush()
        pack = json.loads(body)
        for p in pack["provisions"]:
            if hashlib.sha256(p["source_html"].encode()).hexdigest() != p["sha256"]:
                raise PackIntegrityError(f"{key} s.{p['number']}: text does not match its checksum")
        session.add(Act(
            key=key, source_act_id=pack["act_id"], title=pack["title"], act_number=pack["act_number"],
            act_year=int(pack["act_year"]) if pack["act_year"] else None,
            enactment_date=parse_plain_date(pack["enactment_date"]),
            commencement_date=parse_plain_date(pack["commencement_source_text"]),
            commencement_source_text=pack["commencement_source_text"],
            repealed=pack["repealed_flag"] == "true", territory=pack["territory"],
            legislative_history_html=pack["legislative_history_html"],
            source_url=pack["source_url"], source_uuid=pack["source_uuid"],
            retrieved_at=datetime.fromisoformat(pack["retrieved_at"]), pack_sha256=digest,
            provisions=[Provision(
                number=p["number"], order=p["order"], title=p["title"], text=p["text"],
                source_html=p["source_html"], source_url=p["source_url"],
                source_uuid=p["source_uuid"], sha256=p["sha256"],
                footnotes="\n".join(html_to_text(f) for f in _footnotes(p)),
                amendments=parse_footnotes(_footnotes(p)),
            ) for p in pack["provisions"]],
        ))
        loaded += 1
    loaded += _load_constitution(session, root)
    session.commit()
    return loaded


CONSTITUTION_KEY = "constitution-of-india"


def _load_constitution(session: Session, root: Path) -> int:
    """Selected Articles extracted from the official PDF on India Code (see scripts/ingest_constitution.py)."""
    lock_path = root / "manifests/constitution.lock.json"
    if not lock_path.exists():
        return 0
    lock = json.loads(lock_path.read_text())
    body = (root / "constitution/selected-articles.json").read_text()
    digest = hashlib.sha256(body.encode()).hexdigest()
    if digest != lock["sha256"]:
        raise PackIntegrityError("constitution pack does not match its lock file")
    existing = session.scalar(select(Act).where(Act.key == CONSTITUTION_KEY))
    if existing and existing.pack_sha256 == digest:
        return 0
    if existing:
        session.delete(existing)
        session.flush()
    pack = json.loads(body)
    src = pack["source"]
    session.add(Act(
        key=CONSTITUTION_KEY, source_act_id=src["pdf_sha256"], title="The Constitution of India (selected Articles)",
        act_number=None, act_year=None, enactment_date=None, commencement_date=None,
        commencement_source_text="Not taken from source metadata; see Article 394 of the Constitution (not in this extract).",
        repealed=False, territory="CENTRAL", legislative_history_html=None, source_url=src["handle_url"],
        source_uuid=src["content_url"].split("/")[-2], retrieved_at=datetime.fromisoformat(pack["retrieved_at"]),
        pack_sha256=digest,
        provisions=[Provision(number=p["number"], order=float(i), title=p["title"], text=p["text"], source_html=p["text"],
                              source_url=src["handle_url"], source_uuid=f"article-{p['number']}", sha256=p["sha256"])
                    for i, p in enumerate(pack["provisions"])]))
    return 1
