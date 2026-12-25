from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from ngj.calculation_engine import money as calc
from ngj.cases.models import User, now
from ngj.resolution.models import CaseCalculation, Settlement, SettlementRange
from ngj.security import audit
from ngj.security.auth import SIDE_OF_ROLE, current_user, membership
from ngj.shared.db import get_session

router = APIRouter(tags=["resolution"])
PARTIES = {"party_a", "party_b"}
KINDS = {"partial_payment", "instalments", "refund", "replacement", "repair", "contract_completion", "other"}
REVIEW_NOTE = ("Draft only. A settlement should be reviewed by a qualified lawyer before signing. NewGenJudge does "
               "not move money, execute documents or enforce anything.")


class CalcRequest(BaseModel):
    kind: str = Field(pattern="^(outstanding|simple_interest|compound_interest|deposit_refund)$")
    amount: Decimal = Field(ge=0, max_digits=16, decimal_places=2)
    payments: list[Decimal] = []
    deductions: dict[str, Decimal] = {}
    annual_rate_percent: Decimal | None = Field(None, ge=0, le=100)
    start: date | None = None
    end: date | None = None
    periods_per_year: int = Field(12, ge=1, le=365)
    basis: str = Field("", max_length=500)
    evidence_ids: list[int] = []


@router.post("/cases/{case_id}/calculations", status_code=201)
def add_calculation(case_id: str, body: CalcRequest, user: User = Depends(current_user),
                    session: Session = Depends(get_session)):
    membership(session, case_id, user)
    try:
        if body.kind == "outstanding":
            c = calc.outstanding(body.amount, body.payments, body.evidence_ids)
        elif body.kind == "deposit_refund":
            c = calc.deposit_refund(body.amount, body.deductions, body.evidence_ids)
        else:
            if body.annual_rate_percent is None or not body.start or not body.end:
                raise ValueError("rate, start and end are required for interest")
            fn = calc.simple_interest if body.kind == "simple_interest" else calc.compound_interest
            extra = {} if body.kind == "simple_interest" else {"periods_per_year": body.periods_per_year}
            c = fn(body.amount, body.annual_rate_percent, body.start, body.end, basis=body.basis,
                   evidence_ids=body.evidence_ids, **extra)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    session.add(CaseCalculation(case_id=case_id, created_by=user.id, data=c.dict()))
    session.commit()
    return c.dict()


@router.get("/cases/{case_id}/calculations")
def list_calculations(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    membership(session, case_id, user)
    return [r.data for r in session.scalars(select(CaseCalculation).where(CaseCalculation.case_id == case_id))]


class Obligation(BaseModel):
    by_side: str = Field(pattern="^(A|B)$")
    description: str = Field(min_length=3, max_length=500)
    due: date | None = None


class Proposal(BaseModel):
    kind: str
    terms: str = Field(min_length=10, max_length=5000)
    amount: Decimal | None = Field(None, ge=0, max_digits=16, decimal_places=2)
    obligations: list[Obligation] = Field([], max_length=24)


def _view(s: Settlement) -> dict:
    return {"id": s.id, "kind": s.kind, "terms": s.terms, "amount": s.amount, "status": s.status,
            "approved_by_sides": sorted(s.approvals), "obligations": s.obligations, "created_at": s.created_at,
            "note": REVIEW_NOTE}


def _get(session: Session, case_id: str, settlement_id: int) -> Settlement:
    s = session.get(Settlement, settlement_id)
    if s is None or s.case_id != case_id:
        raise HTTPException(404, "Proposal not found")
    return s


@router.post("/cases/{case_id}/settlements", status_code=201)
def propose(case_id: str, body: Proposal, user: User = Depends(current_user), session: Session = Depends(get_session)):
    me = membership(session, case_id, user, PARTIES | {"mediator"})
    if body.kind not in KINDS:
        raise HTTPException(422, "Unknown proposal kind")
    s = Settlement(case_id=case_id, proposed_by=user.id, kind=body.kind, terms=body.terms, amount=body.amount,
                   obligations=[{"id": i, **o.model_dump(mode="json"), "done_at": None, "confirmed_at": None}
                                for i, o in enumerate(body.obligations, 1)])
    side = SIDE_OF_ROLE[me.role]
    if side:  # proposing is approving, for the proposer's own side only
        s.approvals = {side: {"user_id": user.id, "at": now().isoformat()}}
    session.add(s)
    session.flush()
    audit.record(session, "settlement.proposed", case_id=case_id, actor_id=user.id, settlement_id=s.id)
    session.commit()
    return _view(s)


@router.get("/cases/{case_id}/settlements")
def list_settlements(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    membership(session, case_id, user)
    return [_view(s) for s in session.scalars(select(Settlement).where(Settlement.case_id == case_id).order_by(Settlement.id))]


class Decision(BaseModel):
    approve: bool


@router.post("/cases/{case_id}/settlements/{settlement_id}/decision")
def decide(case_id: str, settlement_id: int, body: Decision, user: User = Depends(current_user),
           session: Session = Depends(get_session)):
    """Recorded as accepted only when a party from each side has explicitly approved."""
    me = membership(session, case_id, user, PARTIES)
    s = _get(session, case_id, settlement_id)
    if s.status != "proposed":
        raise HTTPException(409, f"This proposal is already {s.status}")
    side = SIDE_OF_ROLE[me.role]
    if body.approve:
        s.approvals = {**s.approvals, side: {"user_id": user.id, "at": now().isoformat()}}
        if {"A", "B"} <= set(s.approvals):
            s.status = "accepted"
    else:
        s.status = "rejected"
    audit.record(session, "settlement.decision", case_id=case_id, actor_id=user.id, settlement_id=s.id,
                 approve=body.approve, status=s.status)
    session.commit()
    return _view(s)


@router.post("/cases/{case_id}/settlements/{settlement_id}/obligations/{obligation_id}")
def obligation(case_id: str, settlement_id: int, obligation_id: int, user: User = Depends(current_user),
               session: Session = Depends(get_session)):
    """The side that owes the obligation marks it done; the other side confirms it."""
    me = membership(session, case_id, user, PARTIES)
    s = _get(session, case_id, settlement_id)
    if s.status != "accepted":
        raise HTTPException(409, "Obligations are tracked only for an accepted settlement")
    o = next((o for o in s.obligations if o["id"] == obligation_id), None)
    if o is None:
        raise HTTPException(404, "Obligation not found")
    side = SIDE_OF_ROLE[me.role]
    if side == o["by_side"] and not o["done_at"]:
        o["done_at"] = now().isoformat()
    elif side != o["by_side"] and o["done_at"] and not o["confirmed_at"]:
        o["confirmed_at"] = now().isoformat()
    else:
        raise HTTPException(409, "Nothing for you to do on this obligation right now")
    flag_modified(s, "obligations")
    audit.record(session, "settlement.obligation_updated", case_id=case_id, actor_id=user.id, settlement_id=s.id,
                 obligation_id=obligation_id)
    session.commit()
    return _view(s)


class Range(BaseModel):
    amount: Decimal = Field(ge=0, max_digits=16, decimal_places=2)


@router.put("/cases/{case_id}/settlement-range")
def set_range(case_id: str, body: Range, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Party A: the least you would accept. Party B: the most you would pay. Private."""
    side = SIDE_OF_ROLE[membership(session, case_id, user, PARTIES).role]
    row = session.scalar(select(SettlementRange).where(SettlementRange.case_id == case_id, SettlementRange.side == side))
    if row:
        row.amount, row.set_by = body.amount, user.id
    else:
        session.add(SettlementRange(case_id=case_id, side=side, amount=body.amount, set_by=user.id))
    audit.record(session, "settlement.range_set", case_id=case_id, actor_id=user.id, side=side)
    session.commit()
    return {"side": side, "recorded": True}


@router.get("/cases/{case_id}/settlement-zone")
def zone(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Whether the two private limits overlap. Neither figure is revealed."""
    membership(session, case_id, user)
    rows = {r.side: r.amount for r in session.scalars(select(SettlementRange).where(SettlementRange.case_id == case_id))}
    if set(rows) != {"A", "B"}:
        return {"both_recorded": False, "overlap": None}
    return {"both_recorded": True, "overlap": rows["B"] >= rows["A"],
            "meaning": "An overlap means there is some figure both sides have said they could live with. "
                       "It is not a proposal, and neither side is asked to accept anything."}
