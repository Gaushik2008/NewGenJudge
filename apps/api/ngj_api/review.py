"""Reviewer workspace. A reviewer is a signed-in user who has recorded a declaration of their
qualification. The system stores that declaration and shows it beside every review; it does not
and cannot verify it, and no review is ever created by the system itself."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.cases.models import User
from ngj.precedent_engine.models import Judgment, JudgmentHolding, Treatment
from ngj.review.models import TARGETS, VERDICTS, Review
from ngj.security import audit
from ngj.security.auth import current_user
from ngj.shared.db import get_session

router = APIRouter(prefix="/review", tags=["review"])
UNVERIFIED = "Qualification is self-declared by the reviewer and has not been verified by NewGenJudge."
STATUS = {"approved": "reviewer_approved", "disputed": "reviewer_disputed", "corrected": "reviewer_corrected",
          "needs_more_work": "reviewer_needs_more_work"}


class Declaration(BaseModel):
    declaration: str = Field(min_length=10, max_length=500)


@router.put("/declaration")
def declare(body: Declaration, user: User = Depends(current_user), session: Session = Depends(get_session)):
    user.reviewer_declaration = body.declaration.strip()
    audit.record(session, "reviewer.declared", actor_id=user.id)
    session.commit()
    return {"declaration": user.reviewer_declaration, "note": UNVERIFIED}


@router.get("/declaration")
def read_declaration(user: User = Depends(current_user)):
    return {"declaration": user.reviewer_declaration, "note": UNVERIFIED}


def _item(session: Session, kind: str, row) -> dict:
    if kind == "holding":
        j = session.get(Judgment, row.judgment_id)
        return {"target_type": "holding", "target_id": str(row.id), "judgment": j.key, "title": j.title, "citation": j.citation,
                "kind": row.kind, "text": row.text, "report_pages": row.report_pages, "review_status": row.review_status,
                "question": "Does this headnote passage state a holding of the Court (ratio), as opposed to a submission or an aside?"}
    citing, cited = session.get(Judgment, row.citing_id), session.get(Judgment, row.cited_id) if row.cited_id else None
    return {"target_type": "treatment", "target_id": str(row.id), "citing": citing.key, "citing_title": citing.title,
            "cited": cited.key if cited else None, "cited_text": row.cited_text, "treatment": row.treatment, "passage": row.passage,
            "source": row.source, "review_status": row.review_status,
            "question": "Did the later judgment treat the earlier case this way?"}


@router.get("/queue")
def queue(type: str = Query("holding", pattern="^(holding|treatment)$"), status: str = "unreviewed",
          judgment: str | None = None, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
          _: User = Depends(current_user), session: Session = Depends(get_session)):
    model = JudgmentHolding if type == "holding" else Treatment
    q = select(model).where(model.review_status == status)
    if judgment:
        j = session.scalar(select(Judgment).where(Judgment.key == judgment))
        if j is None:
            raise HTTPException(404, "Judgment not in the corpus")
        q = q.where((model.judgment_id if type == "holding" else model.citing_id) == j.id)
    rows = session.scalars(q.order_by(model.id).offset(offset).limit(limit)).all()
    return {"type": type, "status": status, "items": [_item(session, type, r) for r in rows]}


class NewReview(BaseModel):
    target_type: str
    target_id: str = Field(max_length=120)
    verdict: str
    note: str = Field("", max_length=4000)
    correction: str = Field("", max_length=8000)
    checks: list[str] = []   # replay packets only: the checks the reviewer confirms having made


# What a reviewer has to have checked before a replay packet may be used for evaluation.
REPLAY_CHECKS = ("factual_completeness", "no_outcome_leakage", "party_positions_accurate", "law_as_it_stood_then",
                 "target_judgment_excluded", "later_judgments_excluded")


@router.post("", status_code=201)
def submit(body: NewReview, user: User = Depends(current_user), session: Session = Depends(get_session)):
    if body.target_type not in TARGETS or body.verdict not in VERDICTS:
        raise HTTPException(422, f"target_type must be one of {sorted(TARGETS)} and verdict one of {sorted(VERDICTS)}")
    if not user.reviewer_declaration:
        raise HTTPException(403, "Record your qualification first (PUT /review/declaration). It is shown beside every review you make.")
    if body.verdict == "corrected" and not body.correction.strip():
        raise HTTPException(422, "A correction needs the corrected text")
    target = None
    if body.target_type in ("holding", "treatment"):
        model = JudgmentHolding if body.target_type == "holding" else Treatment
        target = session.get(model, int(body.target_id)) if body.target_id.isdigit() else None
        if target is None:
            raise HTTPException(404, "Nothing to review with that id")
    if body.target_type == "replay_packet":
        from ngj.replay.candidates import build
        j = session.scalar(select(Judgment).where(Judgment.key == body.target_id))
        cand = build(session, j) if j else None
        if cand is None:
            raise HTTPException(404, "No replay candidate for that judgment")
        if body.verdict == "approved" and not cand["leakage_report"]["clean"]:
            raise HTTPException(409, "This candidate still contains identifying or outcome words; it cannot be approved as it stands")
        missing = [c for c in REPLAY_CHECKS if c not in body.checks]
        if body.verdict in ("approved", "corrected") and missing:
            raise HTTPException(422, "A replay packet is approved only when the reviewer confirms every check. Not confirmed: " + ", ".join(missing))
        if body.checks:
            body.note = ("Checks confirmed by the reviewer: " + ", ".join(c for c in REPLAY_CHECKS if c in body.checks) + ". " + body.note)[:4000]
    previous = session.scalar(select(Review).where(Review.target_type == body.target_type, Review.target_id == body.target_id,
                                                   Review.reviewer_id == user.id).order_by(Review.id.desc()))
    r = Review(target_type=body.target_type, target_id=body.target_id, reviewer_id=user.id,
               declared_qualification=user.reviewer_declaration, verdict=body.verdict, note=body.note, correction=body.correction,
               supersedes_id=previous.id if previous else None)
    session.add(r)
    if target is not None:
        target.review_status = STATUS[body.verdict]
    session.flush()
    audit.record(session, "review.recorded", actor_id=user.id, target_type=body.target_type, target_id=body.target_id,
                 verdict=body.verdict, review_id=r.id)
    session.commit()
    return _view(session, r)


def _view(session: Session, r: Review) -> dict:
    return {"id": r.id, "target_type": r.target_type, "target_id": r.target_id, "verdict": r.verdict, "note": r.note,
            "correction": r.correction, "supersedes_id": r.supersedes_id, "created_at": r.created_at,
            "reviewer": session.get(User, r.reviewer_id).display_name, "declared_qualification": r.declared_qualification,
            "qualification_note": UNVERIFIED}


@router.get("/history/{target_type}/{target_id}")
def history(target_type: str, target_id: str, _: User = Depends(current_user), session: Session = Depends(get_session)):
    rows = session.scalars(select(Review).where(Review.target_type == target_type, Review.target_id == target_id).order_by(Review.id))
    return [_view(session, r) for r in rows]


@router.get("/export")
def export(_: User = Depends(current_user), session: Session = Depends(get_session)):
    """Everything reviewed so far, as one packet a reviewer or auditor can take away."""
    rows = session.scalars(select(Review).order_by(Review.id)).all()
    return {"note": "Reviews recorded in this installation. " + UNVERIFIED + " A review records one person's view; it is not a "
                    "certification by NewGenJudge.", "count": len(rows), "reviews": [_view(session, r) for r in rows]}
