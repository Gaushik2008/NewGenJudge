"""Append-only audit trail. Each event's hash covers the previous event's hash, so editing or
removing an earlier row breaks every hash after it.

shortcut: the chain is global and appended without a lock; under concurrent writers on
PostgreSQL take an advisory lock here before reading the last hash.
"""
import hashlib
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.cases.models import AuditEvent, now

GENESIS = "0" * 64


def _digest(prev: str, case_id, actor_id, type_: str, data: dict, created_at) -> str:
    body = json.dumps([prev, case_id, actor_id, type_, data, created_at.isoformat()], sort_keys=True, default=str)
    return hashlib.sha256(body.encode()).hexdigest()


def record(session: Session, type_: str, *, case_id: str | None = None, actor_id: str | None = None,
           **data) -> AuditEvent:
    """Never put document contents, passwords or tokens in `data`; ids and outcomes only."""
    session.flush()
    prev = session.scalar(select(AuditEvent.hash).order_by(AuditEvent.id.desc()).limit(1)) or GENESIS
    at = now()
    event = AuditEvent(case_id=case_id, actor_id=actor_id, type=type_, data=data, created_at=at, prev_hash=prev,
                       hash=_digest(prev, case_id, actor_id, type_, data, at))
    session.add(event)
    session.flush()
    return event


def verify_chain(session: Session) -> int | None:
    """None when intact, else the id of the first event that does not verify."""
    prev = GENESIS
    for e in session.scalars(select(AuditEvent).order_by(AuditEvent.id)):
        if e.prev_hash != prev or e.hash != _digest(prev, e.case_id, e.actor_id, e.type, e.data, e.created_at):
            return e.id
        prev = e.hash
    return None
