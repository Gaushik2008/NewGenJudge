import secrets
from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.cases.models import AuditEvent, Case, CaseMember, Invitation, Submission, User, now
from ngj.evidence_engine import files
from ngj.security import audit, scope_guard
from ngj.security.auth import SIDE_OF_ROLE, current_user, membership, token_hash
from ngj.shared.db import get_session

router = APIRouter(tags=["cases"])
PARTIES = {"party_a", "party_b"}
INVITABLE = set(SIDE_OF_ROLE) - {"party_a"}


class NewCase(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    summary: str = Field(min_length=20, max_length=20_000)
    state: str | None = Field(None, max_length=80)
    dispute_date: date | None = None
    amount_claimed: Decimal | None = Field(None, ge=0, max_digits=16, decimal_places=2)


class Invite(BaseModel):
    email: EmailStr
    role: str


class Accept(BaseModel):
    token: str = Field(max_length=200)


class Consent(BaseModel):
    process_case: bool
    external_ai: bool = False


class NewSubmission(BaseModel):
    statement: str = Field(min_length=10, max_length=50_000)
    relief_sought: str = Field("", max_length=5_000)
    confidential: bool = False


def case_view(case: Case, me: CaseMember) -> dict:
    return {
        "id": case.id, "title": case.title, "summary": case.summary, "category": case.category,
        "scope_status": case.scope_status, "scope_reasons": case.scope_reasons, "state": case.state,
        "dispute_date": case.dispute_date, "amount_claimed": case.amount_claimed, "status": case.status,
        "created_at": case.created_at, "my_role": me.role, "my_consent": me.consent_at is not None,
        "my_external_ai_consent": me.external_ai_consent,
        "members": [{"user_id": m.user_id, "display_name": m.user.display_name, "role": m.role,
                     "consented": m.consent_at is not None} for m in case.members if m.revoked_at is None],
        "one_sided": not any(m.role == "party_b" and m.revoked_at is None for m in case.members),
    }


@router.post("/scope/check")
def scope_check(body: NewCase, _: User = Depends(current_user)):
    d = scope_guard.classify(f"{body.title}. {body.summary}")
    return {"status": d.status, "category": d.category, "reasons": d.reasons, "may_proceed": d.may_proceed}


@router.post("/cases", status_code=201)
def create_case(body: NewCase, user: User = Depends(current_user), session: Session = Depends(get_session)):
    decision = scope_guard.classify(f"{body.title}. {body.summary}")
    if not decision.may_proceed:
        audit.record(session, "case.rejected_by_scope_guard", actor_id=user.id, status=decision.status)
        session.commit()
        raise HTTPException(422, {"scope_status": decision.status, "reasons": decision.reasons})
    case = Case(title=body.title.strip(), summary=body.summary, category=decision.category,
                scope_status=decision.status, scope_reasons=decision.reasons, state=body.state,
                dispute_date=body.dispute_date, amount_claimed=body.amount_claimed, created_by=user.id)
    case.members.append(CaseMember(user_id=user.id, role="party_a"))
    session.add(case)
    session.flush()
    audit.record(session, "case.created", case_id=case.id, actor_id=user.id, category=case.category)
    session.commit()
    return case_view(case, case.members[0])


@router.get("/cases")
def list_cases(user: User = Depends(current_user), session: Session = Depends(get_session)):
    rows = session.scalars(select(CaseMember).where(CaseMember.user_id == user.id, CaseMember.revoked_at.is_(None)))
    return [case_view(m.case, m) for m in rows]


@router.get("/cases/{case_id}")
def get_case(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    me = membership(session, case_id, user)
    return case_view(me.case, me)


@router.post("/cases/{case_id}/invitations", status_code=201)
def invite(case_id: str, body: Invite, user: User = Depends(current_user), session: Session = Depends(get_session)):
    me = membership(session, case_id, user, PARTIES)
    if body.role not in INVITABLE:
        raise HTTPException(422, "Unknown role")
    my_side = SIDE_OF_ROLE[me.role]
    # A party may add people to its own side, the other party, or neutral roles; never staff the other side.
    if SIDE_OF_ROLE[body.role] not in (my_side, None) and body.role != "party_b":
        raise HTTPException(403, "You can only add representatives to your own side")
    if body.role == "party_b" and any(m.role == "party_b" and m.revoked_at is None for m in me.case.members):
        raise HTTPException(409, "Party B has already joined")
    token = secrets.token_urlsafe(32)
    session.add(Invitation(case_id=case_id, email=body.email.lower(), role=body.role, token_hash=token_hash(token),
                           invited_by=user.id, expires_at=now() + timedelta(days=14)))
    audit.record(session, "case.invitation_created", case_id=case_id, actor_id=user.id, role=body.role)
    session.commit()
    # The token is shown once. Sending it (email, message) is left to the inviter.
    return {"token": token, "role": body.role, "expires_in_days": 14}


@router.post("/invitations/accept")
def accept(body: Accept, user: User = Depends(current_user), session: Session = Depends(get_session)):
    inv = session.scalar(select(Invitation).where(
        Invitation.token_hash == token_hash(body.token), Invitation.accepted_at.is_(None),
        Invitation.revoked_at.is_(None), Invitation.expires_at > now()))
    if inv is None or inv.email != user.email:
        raise HTTPException(404, "Invitation not found, expired, or issued to a different email")
    existing = session.scalar(select(CaseMember).where(CaseMember.case_id == inv.case_id, CaseMember.user_id == user.id))
    if existing and existing.revoked_at is None:
        raise HTTPException(409, "You are already on this case")
    if existing:
        session.delete(existing)
        session.flush()
    member = CaseMember(case_id=inv.case_id, user_id=user.id, role=inv.role)
    session.add(member)
    inv.accepted_at = now()
    audit.record(session, "case.member_joined", case_id=inv.case_id, actor_id=user.id, role=inv.role)
    session.commit()
    return case_view(member.case, member)


@router.post("/cases/{case_id}/consent")
def consent(case_id: str, body: Consent, user: User = Depends(current_user), session: Session = Depends(get_session)):
    me = membership(session, case_id, user)
    me.consent_at = now() if body.process_case else None
    me.external_ai_consent = body.process_case and body.external_ai
    audit.record(session, "case.consent_changed", case_id=case_id, actor_id=user.id,
                 process_case=body.process_case, external_ai=me.external_ai_consent)
    session.commit()
    return {"consented": me.consent_at is not None, "external_ai": me.external_ai_consent}


@router.delete("/cases/{case_id}/members/{user_id}", status_code=204)
def revoke(case_id: str, user_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    me = membership(session, case_id, user, PARTIES)
    target = session.scalar(select(CaseMember).where(CaseMember.case_id == case_id, CaseMember.user_id == user_id,
                                                     CaseMember.revoked_at.is_(None)))
    if target is None:
        raise HTTPException(404, "Member not found")
    same_side = SIDE_OF_ROLE[target.role] == SIDE_OF_ROLE[me.role]
    if target.role in PARTIES or not (same_side or SIDE_OF_ROLE[target.role] is None and target.user_id != user.id
                                      and me.role == "party_a"):
        raise HTTPException(403, "You can only remove representatives from your own side")
    target.revoked_at = now()
    audit.record(session, "case.access_revoked", case_id=case_id, actor_id=user.id, removed=user_id)
    session.commit()


@router.post("/cases/{case_id}/submissions", status_code=201)
def submit(case_id: str, body: NewSubmission, user: User = Depends(current_user), session: Session = Depends(get_session)):
    me = membership(session, case_id, user)
    side = SIDE_OF_ROLE[me.role]
    if side is None:
        raise HTTPException(403, "Only a party or its representative can make a submission")
    if me.consent_at is None:
        raise HTTPException(409, "Give consent to processing before making a submission")
    recheck = scope_guard.classify(body.statement)
    if recheck.status == "criminal_rejected" or recheck.status == "mixed_requires_review":
        me.case.status = "halted_scope_review"
        audit.record(session, "case.halted_by_scope_guard", case_id=case_id, actor_id=user.id, status=recheck.status)
        session.commit()
        raise HTTPException(422, {"scope_status": recheck.status, "reasons": recheck.reasons})
    sub = Submission(case_id=case_id, side=side, author_id=user.id, statement=body.statement,
                     relief_sought=body.relief_sought, confidential=body.confidential)
    session.add(sub)
    audit.record(session, "case.submission_added", case_id=case_id, actor_id=user.id, side=side,
                 confidential=body.confidential)
    session.commit()
    return {"id": sub.id, "side": side}


@router.get("/cases/{case_id}/submissions")
def submissions(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    me = membership(session, case_id, user)
    side = SIDE_OF_ROLE[me.role]
    rows = session.scalars(select(Submission).where(Submission.case_id == case_id).order_by(Submission.id))
    # Confidential submissions are visible to the submitting side only (not to the other side or neutrals).
    return [{"id": s.id, "side": s.side, "statement": s.statement, "relief_sought": s.relief_sought,
             "confidential": s.confidential, "created_at": s.created_at}
            for s in rows if not s.confidential or s.side == side]


@router.get("/cases/{case_id}/audit")
def audit_trail(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    membership(session, case_id, user)
    rows = session.scalars(select(AuditEvent).where(AuditEvent.case_id == case_id).order_by(AuditEvent.id))
    return [{"id": e.id, "type": e.type, "actor_id": e.actor_id, "data": e.data, "at": e.created_at, "hash": e.hash}
            for e in rows]


@router.delete("/cases/{case_id}")
def delete_case(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Deleted at once while only Party A is on the case; once Party B has joined, both must ask."""
    me = membership(session, case_id, user, PARTIES)
    case = me.case
    parties = {m.user_id for m in case.members if m.role in PARTIES and m.revoked_at is None}
    requested = set(case.deletion_requested_by) | {user.id}
    if parties <= requested:
        audit.record(session, "case.deleted", case_id=case_id, actor_id=user.id)
        session.delete(case)
        session.commit()
        files.delete_case_files(case_id)  # after the commit: a failed delete must not leave rows without files
        return {"deleted": True}
    case.deletion_requested_by = sorted(requested)
    audit.record(session, "case.deletion_requested", case_id=case_id, actor_id=user.id)
    session.commit()
    return {"deleted": False, "waiting_for_other_party": True}
