import asyncio
import json

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, PlainTextResponse, Response, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from ngj.cases.models import User
from ngj.debate_engine.models import Proceeding, ProceedingEvent
from ngj.evidence_engine.models import Evidence
from ngj.orchestration import report as reports
from ngj.orchestration.runner import ALWAYS_ON, FINAL, MODES, Ctx, advance, stages_for
from ngj.security import audit
from ngj.security.auth import SIDE_OF_ROLE, RateLimit, current_user, membership
from ngj.shared.db import SessionLocal, get_session

router = APIRouter(tags=["proceedings"])
PARTIES = {"party_a", "party_b"}
ACTIVE = ("queued", "running", "waiting_human", "waiting_consent", "waiting_submission", "cancel_requested")
GROUNDS = {"incorrect_facts", "missing_evidence", "misread_contract", "wrong_statute", "inapplicable_precedent",
           "overlooked_authority", "procedural_unfairness", "calculation_error", "new_evidence"}


def run(proceeding_id: str) -> None:
    """Runs in a background task with its own session. shortcut: in-process; the worker
    (apps/worker) picks up anything left queued or stalled if this process dies."""
    with SessionLocal() as session:
        advance(session, proceeding_id)


def _load(session: Session, proceeding_id: str, user: User, roles: set[str] | None = None):
    p = session.get(Proceeding, proceeding_id)
    if p is None:
        raise HTTPException(404, "Proceeding not found")
    return p, membership(session, p.case_id, user, roles)


def summary(p: Proceeding) -> dict:
    st = p.state or {}
    return {"id": p.id, "case_id": p.case_id, "kind": p.kind, "parent_id": p.parent_id, "status": p.status,
            "stage": p.stage, "stages": stages_for(p), "mode": (p.options or {}).get("mode", "comprehensive"), "error": p.error, "provider": p.provider, "model": p.model,
            "tokens_used": p.tokens_used, "labels": st.get("labels", []), "round": st.get("round", 0),
            "questions": st.get("questions", []), "created_at": p.created_at, "updated_at": p.updated_at,
            "has_report": "report" in st}


EXPERIMENTAL_MODES = {"symbolic": {
    "target": "under a minute on a fast hosted provider (a target, not a promise)",
    "model_calls": "2 independent readings of fixed legal conditions; a third only where they differ",
    "performs": ["The dispute is matched to a provisional rule template", "Two independent readings of each condition against the record",
                 "Optional: both advocates challenge the table, on every condition or only where a rule finds a reason (adaptive)",
                 "A result that follows from the conditions by rule; who is bound is decided first"],
    "omits": ["Advocates' openings and debate", "Retrieval of judgments", "Cross-examination questions", "ReverseTrial", "Stress test",
              "Label-swap bias test", "Independent review"],
    "warning": "EXPERIMENTAL. The rule templates were drafted by the system's authors and have not been reviewed by a lawyer. "
               "They are not law. Only money claims, refunds, supply, delay, consumer complaints and Tamil Nadu deposits have a template; "
               "anything else falls to a general contract template.",
}}


class Start(BaseModel):
    # "symbolic" is experimental: GET /modes lists it apart from the three modes, with its warning
    mode: str = Field("comprehensive", pattern="^(express|standard|comprehensive|symbolic)$")
    max_rounds: int = Field(2, ge=1, le=4)
    skip_human: bool = False
    label_swap_test: bool = True
    # symbolic mode only: whether the two advocates may challenge the rule table. adaptive = only where a rule finds a reason
    advocacy: str = Field("off", pattern="^(off|adaptive|always)$")


@router.get("/modes")
def modes():
    """What each execution mode does and leaves out. The safeguards in `always_on` run in every mode."""
    return {"modes": MODES, "always_on": ALWAYS_ON, "experimental": EXPERIMENTAL_MODES}


_start_limit = RateLimit(limit=30, window_seconds=3600)  # each run costs model time: cap starts per address


@router.post("/cases/{case_id}/proceedings", status_code=202, dependencies=[Depends(_start_limit)])
def start(case_id: str, body: Start, tasks: BackgroundTasks, user: User = Depends(current_user),
          session: Session = Depends(get_session)):
    membership(session, case_id, user, PARTIES)
    if session.scalar(select(Proceeding).where(Proceeding.case_id == case_id, Proceeding.status.in_(ACTIVE))):
        raise HTTPException(409, "A proceeding is already in progress for this case")
    p = Proceeding(case_id=case_id, kind="trial", options=body.model_dump(), started_by=user.id)
    session.add(p)
    session.flush()
    audit.record(session, "proceeding.started", case_id=case_id, actor_id=user.id, proceeding_id=p.id)
    session.commit()
    tasks.add_task(run, p.id)
    return summary(p)


@router.get("/cases/{case_id}/proceedings")
def list_proceedings(case_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    membership(session, case_id, user)
    rows = session.scalars(select(Proceeding).where(Proceeding.case_id == case_id).order_by(Proceeding.created_at))
    return [summary(p) for p in rows]


@router.get("/proceedings/{proceeding_id}")
def get(proceeding_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    p, _ = _load(session, proceeding_id, user)
    st = p.state or {}
    return {**summary(p), "state": {k: st.get(k) for k in ("argument_graph", 
        "jurisdiction", "constitutional", "facts", "timeline", "usage", "issues", "openings", "closings", "debate_ended", "reverse_trial", "assessment",
        "assessment_history", "stress_test", "bias_audit", "review", "rejected", "one_sided")}}


@router.get("/proceedings/{proceeding_id}/arguments")
def arguments(proceeding_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    p, _ = _load(session, proceeding_id, user)
    return Ctx(session, p, None).arguments(stage_not=None)


def _events(session: Session, proceeding_id: str, after: int) -> list[dict]:
    rows = session.scalars(select(ProceedingEvent).where(
        ProceedingEvent.proceeding_id == proceeding_id, ProceedingEvent.id > after).order_by(ProceedingEvent.id))
    return [{"id": e.id, "type": e.type, "payload": e.payload, "at": e.at.isoformat()} for e in rows]


@router.get("/proceedings/{proceeding_id}/events")
def events(proceeding_id: str, after: int = 0, user: User = Depends(current_user),
           session: Session = Depends(get_session)):
    _load(session, proceeding_id, user)
    return _events(session, proceeding_id, after)


@router.get("/proceedings/{proceeding_id}/stream")
async def stream(proceeding_id: str, after: int = 0, user: User = Depends(current_user),
                 session: Session = Depends(get_session)):
    """Server-Sent Events. Ends when the proceeding stops or pauses."""
    _load(session, proceeding_id, user)

    async def gen():
        last = after
        while True:
            with SessionLocal() as s:
                batch = _events(s, proceeding_id, last)
                status = s.get(Proceeding, proceeding_id).status
            for e in batch:
                last = e["id"]
                yield f"id: {e['id']}\nevent: {e['type']}\ndata: {json.dumps(e)}\n\n"
            if status not in ("queued", "running", "cancel_requested") and not batch:
                yield f"event: end\ndata: {json.dumps({'status': status})}\n\n"
                return
            await asyncio.sleep(1)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})


class Answer(BaseModel):
    question_id: str
    answer: str = Field(min_length=1, max_length=4000)


@router.post("/proceedings/{proceeding_id}/answers")
def answer(proceeding_id: str, body: Answer, tasks: BackgroundTasks, user: User = Depends(current_user),
           session: Session = Depends(get_session)):
    """Only a person on the side that was asked can answer. Agents never answer for a party."""
    p, me = _load(session, proceeding_id, user)
    if p.status != "waiting_human":
        raise HTTPException(409, "This proceeding is not waiting for answers")
    state = json.loads(json.dumps(p.state))  # deep copy: mutating the loaded value in place is not seen as a change
    q = next((q for q in state.get("questions", []) if q["id"] == body.question_id), None)
    if q is None:
        raise HTTPException(404, "Question not found")
    if SIDE_OF_ROLE[me.role] != q["to_side"]:
        raise HTTPException(403, "This question was put to the other party")
    q.update(answer=body.answer, answered_by=user.id)
    p.state = state
    flag_modified(p, "state")
    audit.record(session, "proceeding.question_answered", case_id=p.case_id, actor_id=user.id,
                 proceeding_id=p.id, question_id=q["id"])
    if all(x["answer"] for x in state["questions"]):
        p.status = "queued"
        tasks.add_task(run, p.id)
    session.commit()
    return summary(p)


class Resume(BaseModel):
    close_questions: bool = False
    token_budget: int | None = Field(None, ge=1_000, le=5_000_000)


@router.post("/proceedings/{proceeding_id}/resume", status_code=202)
def resume(proceeding_id: str, body: Resume, tasks: BackgroundTasks, user: User = Depends(current_user),
           session: Session = Depends(get_session)):
    p, _ = _load(session, proceeding_id, user, PARTIES)
    if p.status in FINAL or p.status == "running":
        raise HTTPException(409, f"Cannot resume a proceeding that is {p.status}")
    if p.status == "halted_budget":
        if body.token_budget is None or body.token_budget <= p.tokens_used:
            raise HTTPException(409, f"This run stopped at its token budget ({p.tokens_used} used). "
                                     "Resume with a larger token_budget to continue.")
        p.options = {**p.options, "token_budget": body.token_budget}
    if body.close_questions:
        p.state = {**p.state, "questions_closed": True}
    p.status = "queued"
    audit.record(session, "proceeding.resumed", case_id=p.case_id, actor_id=user.id, proceeding_id=p.id,
                 closed_questions=body.close_questions)
    session.commit()
    tasks.add_task(run, p.id)
    return summary(p)


@router.post("/proceedings/{proceeding_id}/cancel")
def cancel(proceeding_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    p, _ = _load(session, proceeding_id, user, PARTIES)
    if p.status in FINAL:
        raise HTTPException(409, f"Proceeding is already {p.status}")
    p.status = "cancel_requested" if p.status == "running" else "cancelled"
    audit.record(session, "proceeding.cancelled", case_id=p.case_id, actor_id=user.id, proceeding_id=p.id)
    session.commit()
    return summary(p)


def _child(session: Session, parent: Proceeding, kind: str, options: dict, user: User, keep: tuple[str, ...]) -> Proceeding:
    if parent.status != "completed" or parent.kind not in ("trial", "replay"):
        raise HTTPException(409, "This needs a completed assessment to start from")
    child = Proceeding(case_id=parent.case_id, kind=kind, parent_id=parent.id, started_by=user.id,
                       options={**parent.options, **options},
                       state=json.loads(json.dumps({k: parent.state[k] for k in keep if k in parent.state})))
    session.add(child)
    session.flush()
    audit.record(session, f"proceeding.{kind}_started", case_id=parent.case_id, actor_id=user.id,
                 proceeding_id=child.id, parent_id=parent.id)
    session.commit()
    return child


class WhatIf(BaseModel):
    exclude_evidence_ids: list[int] = Field([], max_length=50)
    assumed_facts: list[str] = Field([], max_length=10)


@router.post("/proceedings/{proceeding_id}/what-if", status_code=202)
def what_if(proceeding_id: str, body: WhatIf, tasks: BackgroundTasks, user: User = Depends(current_user),
            session: Session = Depends(get_session)):
    """A separate hypothetical run. The original proceeding and the case record are not touched."""
    p, _ = _load(session, proceeding_id, user)
    if not body.exclude_evidence_ids and not body.assumed_facts:
        raise HTTPException(422, "Say what to change: exclude evidence or assume a fact")
    known = set(session.scalars(select(Evidence.id).where(Evidence.case_id == p.case_id, Evidence.disclosed.is_(True))))
    if not set(body.exclude_evidence_ids) <= known:
        raise HTTPException(422, "Unknown evidence id")
    child = _child(session, p, "what_if", {"exclude_evidence": body.exclude_evidence_ids,
                                           "assumed_facts": [f[:300] for f in body.assumed_facts],
                                           "label_swap_test": False},
                   user, ("issues", "jurisdiction", "facts", "research", "questions", "openings", "closings", "reverse_trial"))
    tasks.add_task(run, child.id)
    return summary(child)


class Reconsider(BaseModel):
    grounds: list[str] = Field(min_length=1, max_length=9)
    text: str = Field(min_length=10, max_length=5000)
    new_evidence_ids: list[int] = Field([], max_length=50)


@router.post("/proceedings/{proceeding_id}/reconsider", status_code=202)
def reconsider(proceeding_id: str, body: Reconsider, tasks: BackgroundTasks, user: User = Depends(current_user),
               session: Session = Depends(get_session)):
    p, me = _load(session, proceeding_id, user)
    side = SIDE_OF_ROLE[me.role]
    if side is None:
        raise HTTPException(403, "Only a party or its representative can ask for reconsideration")
    if not set(body.grounds) <= GROUNDS:
        raise HTTPException(422, f"Grounds must be among: {', '.join(sorted(GROUNDS))}")
    child = _child(session, p, "reconsideration",
                   {"grounds": {"side": side, "grounds": body.grounds, "text": body.text,
                                "new_evidence_ids": body.new_evidence_ids}},
                   user, ("issues", "jurisdiction", "facts", "research", "questions", "openings", "closings",
                          "reverse_trial", "assessment", "assessment_history", "stress_test", "bias_audit", "judge_research"))
    tasks.add_task(run, child.id)
    return summary(child)


@router.get("/proceedings/{proceeding_id}/report")
def report(proceeding_id: str, format: str = Query("json", pattern="^(json|md|html|pdf)$"),
           user: User = Depends(current_user), session: Session = Depends(get_session)):
    p, _ = _load(session, proceeding_id, user)
    r = (p.state or {}).get("report")
    if r is None:
        raise HTTPException(409, "No report yet: the proceeding has not completed")
    if format != "json":  # reading the report on screen is not an export; downloading a file is
        audit.record(session, "report.exported", case_id=p.case_id, actor_id=user.id, proceeding_id=p.id, format=format)
        session.commit()
    name = f"newgenjudge-{p.id[:8]}"
    if format == "md":
        return PlainTextResponse(reports.to_markdown(r), media_type="text/markdown",
                                 headers={"Content-Disposition": f'attachment; filename="{name}.md"'})
    if format == "html":
        return HTMLResponse(reports.to_html(r), headers={"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})
    if format == "pdf":
        return Response(reports.to_pdf(r), media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{name}.pdf"'})
    return r


@router.get("/proceedings/{proceeding_id}/report/verify")
def verify_report(proceeding_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    p, _ = _load(session, proceeding_id, user)
    r = (p.state or {}).get("report")
    if r is None:
        raise HTTPException(409, "No report yet")
    return {"recorded": r["integrity"]["sha256"], "recomputed": reports.report_hash(r),
            "intact": r["integrity"]["sha256"] == reports.report_hash(r)}


@router.get("/replay")
def replay_list(_: User = Depends(current_user), session: Session = Depends(get_session)):
    from ngj.precedent_engine.models import Judgment
    from ngj.replay.engine import packets
    out = []
    for key, pk in packets().items():
        j = session.scalar(select(Judgment).where(Judgment.key == key))
        if j:
            out.append({"key": key, "title": j.title, "citation": j.citation, "decision_date": j.decision_date,
                        "packet_title": pk["title"], "issues": len(pk["issues"]), "documents": len(pk["documents"])})
    return out


@router.post("/replay/{key}", status_code=202, dependencies=[Depends(_start_limit)])
def replay_start(key: str, tasks: BackgroundTasks, mode: str = Query("comprehensive", pattern="^(express|standard|comprehensive)$"),
                 user: User = Depends(current_user), session: Session = Depends(get_session)):
    from ngj.replay.engine import start
    try:
        p = start(session, user, key, mode)
    except LookupError as exc:
        raise HTTPException(404, "No replay packet or candidate for that judgment") from exc
    except PermissionError as exc:
        raise HTTPException(409, str(exc)) from exc
    tasks.add_task(run, p.id)
    return summary(p)


@router.get("/proceedings/{proceeding_id}/replay")
def replay_comparison(proceeding_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """The reveal. Available only once the replay has finished."""
    from ngj.replay.engine import compare
    p, _ = _load(session, proceeding_id, user)
    if p.kind != "replay":
        raise HTTPException(404, "Not a replay")
    if p.status != "completed":
        raise HTTPException(409, "The actual judgment is revealed only after the replay has finished")
    return compare(session, p)


@router.get("/replay/candidates")
def replay_candidates(only_clean: bool = True, limit: int = Query(100, ge=1, le=500), _: User = Depends(current_user),
                      session: Session = Depends(get_session)):
    """Replay packets prepared by rule from reporters' headnotes, for a reviewer to approve or reject.
    The case identity and result are withheld here; they are shown to the reviewer in the review screen
    only through the judgment's own library page."""
    from ngj.replay.candidates import all_candidates
    items = all_candidates(session, only_clean)
    return {"count": len(items), "approved_for_evaluation": sum(c["usable_for_evaluation"] for c in items),
            "note": "Candidates are prepared by rule and are not verified evaluation packets until a declared reviewer approves them.",
            "items": [{k: v for k, v in c.items() if k != "hidden_until_reveal"} for c in items[:limit]]}
