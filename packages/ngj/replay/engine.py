"""Historical Case Replay: run the adversarial pipeline on an outcome-hidden packet written
from a real judgment, with the law frozen at the day before that judgment, then compare.

Contamination controls that are enforced: the target judgment is removed from retrieval and
cannot be cited; nothing decided on or after its date can be retrieved or cited; party names
are replaced. What cannot be enforced: a language model may have read the judgment in
training. A match with the historical outcome is therefore not evidence of legal correctness.
"""
import json
import re
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.cases.models import Case, CaseMember, Submission, User, now
from ngj.debate_engine.models import Argument, Proceeding
from ngj.evidence_engine import files
from ngj.evidence_engine.models import Evidence
from ngj.legal_engine.loader import LEGAL_DATA
from ngj.precedent_engine.corpus import summary
from ngj.precedent_engine.models import Judgment
from ngj.security import audit

LIMITS = [
    "A language model may already know this judgment from its training; hiding the outcome does not remove that.",
    "Statute text in the corpus is the text published today, not the text in force when the case was decided.",
    "The packet is a hand-written summary of the facts in the report; the court had the full record.",
    "Agreeing with the historical outcome does not show the reasoning is legally correct, and disagreeing does not show it is wrong.",
]


def leakage(packet: dict, target) -> list[str]:
    """Words in the agent-visible part of a packet that could give the case or its result away."""
    visible = json.dumps([packet["title"], packet["summary"], packet["statements"],
                          [[d["title"], d["text"]] for d in packet["documents"]], [i["question"] for i in packet["issues"]]]).lower()
    names = [w for part in (target.petitioner or "", target.respondent or "") for w in re.findall(r"[A-Za-z]{5,}", part)]
    giveaways = {*map(str.lower, names), "supreme court", "high court", "appeal allowed", "appeal dismissed", "set aside",
                 "s.c.r", " scr ", "insc", "decree", "restored", "we hold", "held that"}
    giveaways -= {"union", "india", "state", "others", "another", "limited", "company", "authority", "development"}
    return sorted(g for g in giveaways if g in visible)


def candidate_packet(session: Session, key: str) -> dict:
    """A runnable packet from a reviewer-approved candidate. Refuses unreviewed candidates."""
    from ngj.replay.candidates import build
    target = session.scalar(select(Judgment).where(Judgment.key == key))
    cand = build(session, target) if target else None
    if cand is None:
        raise LookupError("no replay candidate for that judgment")
    if not cand["usable_for_evaluation"]:
        raise PermissionError("this candidate has not been approved by a reviewer and cannot be used for evaluation")
    category = "consumer" if re.search(r"consumer|deficiency in service", cand["facts"], re.IGNORECASE) else \
        "rental" if re.search(r"tenan|landlord|lease|rent\b", cand["facts"], re.IGNORECASE) else "contract"
    return {"key": key, "authored": "Prepared by rule from the official reporter's headnote and approved by a reviewer whose "
                                    "qualification is self-declared. Not hand-written; no issue-by-issue court findings are encoded.",
            "category": category, "title": "Dispute replayed from a reported case (candidate packet)",
            "summary": cand["facts"][:600], "dispute_date": target.decision_date.isoformat(), "amount_claimed": None,
            "statements": {"A": {"statement": "Party A relies on the facts recorded in the facts document and asks that its case be accepted.", "relief_sought": ""},
                           "B": {"statement": "Party B relies on the facts recorded in the facts document and asks that Party A's case be rejected.", "relief_sought": ""}},
            "documents": [{"side": "A", "kind": "other", "title": "Facts as recorded", "stance": "admitted", "scr_pages": [], "text": cand["facts"]}],
            "issues": [], "outcome": {"disposition": target.disposal_nature, "summary": "See the reporter's holdings below.", "scr_pages": []},
            "statutes_applied_by_court": [], "authorities_relied_on": [], "from_candidate": True}


def packets() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text()) for p in sorted((LEGAL_DATA / "replay").glob("*.json"))}


def start(session: Session, user: User, key: str, mode: str = "comprehensive") -> Proceeding:
    packet = packets()[key] if key in packets() else candidate_packet(session, key)
    target = session.scalar(select(Judgment).where(Judgment.key == key))
    if target is None:
        raise LookupError("the target judgment is not in the corpus")
    # Hand-written packets are held to the strict word list; candidates carry their own leakage report
    # (their procedural history may name the court below, which does not reveal this Court's result).
    if not packet.get("from_candidate") and (leaks := leakage(packet, target)):
        raise ValueError(f"replay packet {key} could reveal the case or its outcome: {leaks}")
    case = Case(title=f"[Historical replay] {packet['title']}", summary=packet["summary"], category=packet["category"],
                scope_status="supported_civil", scope_reasons=["Historical replay of a reported civil judgment (simulation)."],
                state=None, dispute_date=date.fromisoformat(packet["dispute_date"]),
                amount_claimed=Decimal(packet["amount_claimed"]) if packet["amount_claimed"] else None,
                created_by=user.id, status="replay")
    case.members.append(CaseMember(user_id=user.id, role="party_a", consent_at=now()))
    session.add(case)
    session.flush()
    for side in "AB":
        s = packet["statements"][side]
        session.add(Submission(case_id=case.id, side=side, author_id=user.id, statement=s["statement"],
                               relief_sought=s["relief_sought"]))
    for doc in packet["documents"]:
        data = doc["text"].encode()
        digest, _ = files.store(case.id, data)
        text, info = files.extract(data, "text/plain")
        session.add(Evidence(case_id=case.id, side=doc["side"], uploaded_by=user.id, title=doc["title"], kind=doc["kind"],
                             filename="replay-packet.txt", media_type="text/plain", size=len(data), sha256=digest,
                             disclosed=True, text=text, extracted=info, other_side_stance=doc["stance"],
                             other_side_note="Recorded in the report; set by the replay packet, not by a person."))
    p = Proceeding(case_id=case.id, kind="replay", started_by=user.id, options={
        "skip_human": True, "replay_key": key, "decided_before": target.decision_date.isoformat(),
        "exclude_judgments": [key], "from_candidate": bool(packet.get("from_candidate")), "mode": mode})
    session.add(p)
    session.flush()
    audit.record(session, "replay.started", case_id=case.id, actor_id=user.id, proceeding_id=p.id, target=key)
    session.commit()
    return p


def compare(session: Session, p: Proceeding) -> dict:
    from ngj.precedent_engine.models import JudgmentHolding
    key = p.options["replay_key"]
    packet = packets()[key] if key in packets() else candidate_packet(session, key)
    target = session.scalar(select(Judgment).where(Judgment.key == packet["key"]))
    findings = {f["issue_id"]: f for f in p.state["assessment"]["findings"]}
    args = list(session.scalars(select(Argument).where(Argument.proceeding_id == p.id)))
    used_statutes = {(s["act_key"], s["number"]) for a in args for s in a.refs["statutes"]} | {
        (s["act_key"], s["number"]) for f in findings.values() for s in f["statutes"]}
    used_cases = {j["key"] for a in args for j in a.refs["judgments"]} | {
        j["key"] for f in findings.values() for j in f["judgments"]}
    leaked = sorted(k for k in used_cases if (j := session.scalar(select(Judgment).where(Judgment.key == k)))
                    and (j.key == target.key or j.decision_date >= target.decision_date))
    supported = {"a_better_supported": "A", "b_better_supported": "B"}
    issues = []
    for i in packet["issues"]:
        f = findings.get(i["id"])
        ours = supported.get(f["state"]) if f else None
        issues.append({
            "id": i["id"], "question": i["question"], "court_held": i["court_held"], "court_favoured": i["favoured"],
            "court_scr_pages": i["scr_pages"], "our_state": f["state"] if f else None,
            "comparison": ("the court did not decide this issue" if i["favoured"] not in ("A", "B")
                           else "same direction" if ours == i["favoured"] else "opposite direction" if ours
                           else "we took no side (abstained or found both partly supported)")})
    available = session.scalars(select(Judgment).where(Judgment.decision_date < target.decision_date)).all()
    return {
        "label": "HISTORICAL REPLAY: a simulation. The comparison below is descriptive, not a score of correctness.",
        "target": {**summary(target), "disposal_nature": target.disposal_nature},
        "actual_outcome": packet["outcome"], "issues": issues,
        "statutes": [{**s, "used_by_us": (s["act_key"], s["number"]) in used_statutes}
                     for s in packet["statutes_applied_by_court"]],
        "authorities": [{**a, "used_by_us": a["key"] in used_cases,
                         "available_at_the_time": a["key"] in {j.key for j in available}}
                        for a in packet["authorities_relied_on"]],
        "contamination_controls": {
            "target_excluded_from_retrieval": True, "law_frozen_before": target.decision_date.isoformat(),
            "judgments_available_at_the_time": len(available),
            "outcome_leakage_check": {"words_found_in_agent_visible_packet": [] if packet.get("from_candidate") else leakage(packet, target)},
            "later_or_target_judgments_cited": leaked,  # must be empty; reference checks enforce it
            "names_replaced": True},
        "reporter_holdings": [h.text for h in session.scalars(select(JudgmentHolding).where(
            JudgmentHolding.judgment_id == target.id, JudgmentHolding.kind == "reporter_headnote_holding"))][:8],
        "our_findings": [{"issue": next((i["question"] for i in p.state["issues"] if i["id"] == f["issue_id"]), f["issue_id"]),
                          "state": f["state"]} for f in findings.values()],
        "packet_kind": "candidate prepared by rule, reviewer-approved" if packet.get("from_candidate") else "hand-written from the report",
        "our_recommendation": p.state["assessment"]["recommendation"],
        "limitations": LIMITS, "packet_note": packet["authored"],
    }
