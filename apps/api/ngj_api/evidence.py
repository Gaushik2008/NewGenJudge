import hashlib
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.calculation_engine import money as calc
from ngj.cases.models import User
from ngj.evidence_engine import files, graph
from ngj.evidence_engine.models import Evidence
from ngj.security import audit
from ngj.security.auth import SIDE_OF_ROLE, current_user, membership
from ngj.shared.db import get_session

router = APIRouter(tags=["evidence"])


def visible(e: Evidence, side: str | None) -> bool:
    return e.disclosed or e.side == side


def view(e: Evidence, full: bool = False) -> dict:
    data = {"id": e.id, "side": e.side, "title": e.title, "kind": e.kind, "filename": e.filename,
            "media_type": e.media_type, "size": e.size, "sha256": e.sha256, "disclosed": e.disclosed,
            "scan_status": e.scan_status, "version_of": e.version_of, "duplicate_of": e.duplicate_of,
            "other_side_stance": e.other_side_stance, "other_side_note": e.other_side_note,
            "created_at": e.created_at, "indicators": e.extracted.get("indicators", []),
            "integrity_note": "The hash shows this file is unchanged since upload. It does not show that "
                              "its contents are true, or that it would be admissible."}
    if full:
        data |= {"text": e.text, "dates": e.extracted.get("dates", []), "amounts": e.extracted.get("amounts", []),
                 "pdf": e.extracted.get("pdf")}
    return data


def _get(session: Session, case_id: str, evidence_id: int, side: str | None) -> Evidence:
    e = session.get(Evidence, evidence_id)
    if e is None or e.case_id != case_id or not visible(e, side):
        raise HTTPException(404, "Evidence not found")
    return e


@router.post("/cases/{case_id}/evidence", status_code=201)
async def upload(case_id: str, file: UploadFile = File(), title: str = Form(min_length=1, max_length=200),
                 kind: str = Form("other"), disclosed: bool = Form(True), version_of: int | None = Form(None),
                 user: User = Depends(current_user), session: Session = Depends(get_session)):
    me = membership(session, case_id, user)
    side = SIDE_OF_ROLE[me.role]
    if side is None:
        raise HTTPException(403, "Only a party or its representative can submit evidence")
    if me.consent_at is None:
        raise HTTPException(409, "Give consent to processing before submitting evidence")
    if kind not in files.KINDS:
        raise HTTPException(422, "Unknown evidence kind")
    data = await file.read(files.MAX_BYTES + 1)
    if len(data) > files.MAX_BYTES:
        raise HTTPException(413, "File is larger than 15 MB")
    if not data:
        raise HTTPException(422, "File is empty")
    try:
        media_type = files.sniff(data)
    except files.RejectedUpload as exc:
        raise HTTPException(415, str(exc)) from exc
    if version_of is not None:
        previous = _get(session, case_id, version_of, side)
        if previous.side != side:
            raise HTTPException(403, "You can only replace your own side's evidence")
    digest, path = files.store(case_id, data)
    status = files.scan(path)
    if status == "infected":
        path.unlink(missing_ok=True)
        audit.record(session, "evidence.rejected_malware", case_id=case_id, actor_id=user.id, sha256=digest)
        session.commit()
        raise HTTPException(422, "The file was rejected by the malware scanner")
    text, info = files.extract(data, media_type)
    duplicate = session.scalar(select(Evidence).where(Evidence.case_id == case_id, Evidence.sha256 == digest))
    e = Evidence(case_id=case_id, side=side, uploaded_by=user.id, title=title.strip(), kind=kind,
                 filename=files.safe_name(file.filename or "file"), media_type=media_type, size=len(data),
                 sha256=digest, disclosed=disclosed, text=text, extracted=info, scan_status=status,
                 version_of=version_of, duplicate_of=duplicate.id if duplicate and visible(duplicate, side) else None)
    session.add(e)
    session.flush()
    doc = graph.node(session, case_id, "document", f"evidence:{e.id}", e.title, side=side, kind=kind)
    party = graph.node(session, case_id, "party", f"party:{side}", f"Party {side}")
    graph.edge(session, doc, "supports", party)
    audit.record(session, "evidence.uploaded", case_id=case_id, actor_id=user.id, evidence_id=e.id, sha256=digest,
                 disclosed=disclosed, scan=status)
    session.commit()
    return view(e)


@router.get("/cases/{case_id}/evidence")
def list_evidence(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    side = SIDE_OF_ROLE[membership(session, case_id, user).role]
    rows = session.scalars(select(Evidence).where(Evidence.case_id == case_id).order_by(Evidence.id))
    return [view(e) for e in rows if visible(e, side)]


@router.get("/cases/{case_id}/evidence/{evidence_id}")
def get_evidence(case_id: str, evidence_id: int, user: User = Depends(current_user),
                 session: Session = Depends(get_session)):
    side = SIDE_OF_ROLE[membership(session, case_id, user).role]
    return view(_get(session, case_id, evidence_id, side), full=True)


@router.get("/cases/{case_id}/evidence/{evidence_id}/file")
def download(case_id: str, evidence_id: int, user: User = Depends(current_user),
             session: Session = Depends(get_session)):
    side = SIDE_OF_ROLE[membership(session, case_id, user).role]
    e = _get(session, case_id, evidence_id, side)
    path = files.stored_path(case_id, e.sha256)
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != e.sha256:
        audit.record(session, "evidence.integrity_failure", case_id=case_id, actor_id=user.id, evidence_id=e.id)
        session.commit()
        raise HTTPException(409, "Stored file is missing or no longer matches its recorded hash")
    audit.record(session, "evidence.downloaded", case_id=case_id, actor_id=user.id, evidence_id=e.id)
    session.commit()
    return FileResponse(path, media_type=e.media_type, filename=e.filename,
                        headers={"X-Content-Type-Options": "nosniff", "Content-Security-Policy": "sandbox"})


@router.post("/cases/{case_id}/evidence/{evidence_id}/disclose")
def disclose(case_id: str, evidence_id: int, user: User = Depends(current_user),
             session: Session = Depends(get_session)):
    side = SIDE_OF_ROLE[membership(session, case_id, user).role]
    e = _get(session, case_id, evidence_id, side)
    if e.side != side:
        raise HTTPException(403, "Only the submitting side can disclose its evidence")
    e.disclosed = True
    audit.record(session, "evidence.disclosed", case_id=case_id, actor_id=user.id, evidence_id=e.id)
    session.commit()
    return view(e)


class Stance(BaseModel):
    stance: str = Field(pattern="^(admitted|disputed)$")
    note: str = Field("", max_length=2000)


@router.post("/cases/{case_id}/evidence/{evidence_id}/stance")
def stance(case_id: str, evidence_id: int, body: Stance, user: User = Depends(current_user),
           session: Session = Depends(get_session)):
    """The opposing side says whether it accepts the document as genuine. Only a human party
    can do this; no agent ever answers for a party."""
    side = SIDE_OF_ROLE[membership(session, case_id, user).role]
    e = _get(session, case_id, evidence_id, side)
    if side is None or e.side == side:
        raise HTTPException(403, "Only the opposing side can admit or dispute a document")
    e.other_side_stance, e.other_side_note = body.stance, body.note
    audit.record(session, "evidence.stance_recorded", case_id=case_id, actor_id=user.id, evidence_id=e.id,
                 stance=body.stance)
    session.commit()
    return view(e)


@router.get("/cases/{case_id}/chronology")
def chronology(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    side = SIDE_OF_ROLE[membership(session, case_id, user).role]
    entries = [{"date": d["date"], "raw": d.get("raw"), "role": d.get("role"), "problem": d.get("problem"),
                "alternative": d.get("alternative"), "evidence_id": e.id, "evidence_title": e.title, "side": e.side,
                "snippet": d["snippet"]}
               for e in session.scalars(select(Evidence).where(Evidence.case_id == case_id))
               if visible(e, side) for d in e.extracted.get("dates", [])]
    # dates that could not be fixed sort last and keep their original text
    return sorted(entries, key=lambda x: (x["date"] is None, x["date"] or "", x["evidence_id"]))


@router.get("/cases/{case_id}/graph")
def case_graph(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    side = SIDE_OF_ROLE[membership(session, case_id, user).role]
    hidden = {f"evidence:{e.id}" for e in session.scalars(select(Evidence).where(Evidence.case_id == case_id))
              if not visible(e, side)}
    return graph.snapshot(session, case_id, hidden)


class InterestRequest(BaseModel):
    principal: Decimal = Field(ge=0, max_digits=16, decimal_places=2)
    annual_rate_percent: Decimal = Field(ge=0, le=100)
    start: date
    end: date
    compound_periods_per_year: int | None = Field(None, ge=1, le=365)
    basis: str = Field("", max_length=500)


@router.post("/calculations/interest")
def interest(body: InterestRequest, _: User = Depends(current_user)):
    try:
        if body.compound_periods_per_year:
            return calc.compound_interest(body.principal, body.annual_rate_percent, body.start, body.end,
                                          body.compound_periods_per_year, body.basis).dict()
        return calc.simple_interest(body.principal, body.annual_rate_percent, body.start, body.end, body.basis).dict()
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
