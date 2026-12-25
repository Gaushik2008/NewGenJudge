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
            ) for p in pack["provisions"]],
        ))
        loaded += 1
    session.commit()
    return loaded
