from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ngj.legal_engine import citations, registry
from ngj.legal_engine.models import Act, Provision
from ngj.legal_engine.search import provision_dict, search_provisions
from ngj.shared.db import get_session

router = APIRouter(prefix="/legal", tags=["legal library"])


def _act(session: Session, key: str) -> Act:
    act = session.scalar(select(Act).where(Act.key == key))
    if act is None:
        raise HTTPException(404, "Act not in the verified corpus")
    return act


@router.get("/acts")
def list_acts(session: Session = Depends(get_session)):
    counts = dict(session.execute(select(Provision.act_id, func.count()).group_by(Provision.act_id)).all())
    return [{
        "key": a.key, "title": a.title, "act_number": a.act_number, "act_year": a.act_year,
        "enactment_date": a.enactment_date, "commencement_date": a.commencement_date,
        "commencement_source_text": a.commencement_source_text, "repealed": a.repealed,
        "territory": a.territory, "source_url": a.source_url, "verified_on": a.retrieved_at.date(),
        "provisions": counts.get(a.id, 0), "pack_sha256": a.pack_sha256,
    } for a in session.scalars(select(Act).order_by(Act.act_year))]


@router.get("/acts/{key}/provisions")
def list_provisions(key: str, session: Session = Depends(get_session)):
    act = _act(session, key)
    rows = session.execute(select(Provision.number, Provision.title).where(Provision.act_id == act.id)
                           .order_by(Provision.order)).all()
    return [{"number": n, "title": t} for n, t in rows]


@router.get("/acts/{key}/provisions/{number}")
def get_provision(key: str, number: str, session: Session = Depends(get_session)):
    act = _act(session, key)
    p = session.scalar(select(Provision).where(Provision.act_id == act.id, Provision.number == number))
    if p is None:
        raise HTTPException(404, "No such provision in the verified corpus")
    return {**provision_dict(p, full=True), "source_html": p.source_html}


@router.get("/acts/{key}/status")
def act_status(key: str, on: date, session: Session = Depends(get_session)):
    return registry.status_on(_act(session, key), on)


@router.get("/evidence-law")
def evidence_law(proceeding_started: date, session: Session = Depends(get_session)):
    return registry.evidence_law_for(session, proceeding_started)


@router.get("/search")
def search(q: str = Query(min_length=2, max_length=500), act: list[str] | None = Query(None),
           k: int = Query(10, ge=1, le=50), session: Session = Depends(get_session)):
    return search_provisions(session, q, act, k)


class VerifyRequest(BaseModel):
    text: str = Field(max_length=200_000)


@router.post("/citations/verify")
def verify_citations(body: VerifyRequest, session: Session = Depends(get_session)):
    return [c.dict() for c in citations.verify(session, body.text)]
