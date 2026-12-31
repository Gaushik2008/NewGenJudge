"""Authority Verification Engine.

Structured agency / representative-capacity reasoning for Indian civil disputes.

The engine is deliberately split into three layers (mirroring the remedy engine):

* :func:`derive_facts` reads the supplied record and the identity graph and produces
  :class:`AuthorityFacts` with a source passage for every fact.  It is conservative: a
  representative's own receipt or assertion is recorded as a *self source*, never as a
  grant of authority.
* :func:`decide_authority` applies the versioned decision table
  (``legal_data/rules/authority-decision-table-v1.json``) to those facts.  It is pure and
  deterministic.
* :func:`assess_authority` is the convenience wrapper used by the symbolic layer; it also
  returns the condition seeds (P3/N2) and the effect on a payment-to-agent element.

Nothing here is a court.  Every rule is a provisional machine reading of the Contract Act
provisions held in the corpus and is marked for lawyer review.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from ngj.evidence_refs.resolver import ReferenceResolver, build_record
from ngj.identity.resolver import IdentityResolution

TABLE_PATH = Path(__file__).resolve().parents[3] / "legal_data" / "rules" / "authority-decision-table-v1.json"

Tri = Literal["established", "not_established", "unknown", "disputed"]
CondStatus = Literal["established", "not_established", "unknown", "disputed", "inapplicable"]


class AuthorityEvidence(BaseModel):
    source: str = ""
    quote: str = ""
    date: str = ""
    note: str = ""


class AuthorityFacts(BaseModel):
    actor: str = ""
    principal: str = ""
    act: str = "the dealing relied on"
    respondent_is_principal: bool = False
    respondent_is_actor: bool = False
    personal_undertaking: bool = False
    # principal-side bases
    express_grant: Tri = "unknown"
    express_grant_ev: list[AuthorityEvidence] = Field(default_factory=list)
    implied_course: Tri = "unknown"
    holding_out: Tri = "unknown"
    ratification: Tri = "unknown"
    # the representative's own word is not a principal source
    only_self_source: bool = False
    self_source_ev: list[AuthorityEvidence] = Field(default_factory=list)
    # termination and notice
    terminated: Tri = "unknown"
    termination_ev: list[AuthorityEvidence] = Field(default_factory=list)
    notice_to_third_party: Tri = "unknown"
    notice_ev: list[AuthorityEvidence] = Field(default_factory=list)
    notice_acknowledged: bool = False
    notice_before_dealing: bool | None = None
    notice_date: str = ""
    dealing_date: str = ""
    # scope and disputes
    act_within_scope: Tri = "unknown"
    disputed_material: bool = False
    notes: list[str] = Field(default_factory=list)


class AuthorityAssessment(BaseModel):
    row_id: str
    title: str
    outcome: str
    binds_principal: bool | None = None
    authority_kind: str = ""
    p3_status: CondStatus = "unknown"
    n2_status: CondStatus = "not_established"
    payment_to_agent_binds: bool | None = None
    seeds: dict[str, dict[str, Any]] = Field(default_factory=dict)
    rationale: list[dict[str, str]] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    facts: AuthorityFacts
    table_version: int = 1

    def audit(self) -> dict[str, Any]:
        return {"row": self.row_id, "outcome": self.outcome, "binds_principal": self.binds_principal,
                "authority_kind": self.authority_kind, "payment_to_agent_binds": self.payment_to_agent_binds,
                "p3": self.p3_status, "n2": self.n2_status, "open_questions": self.open_questions}


@lru_cache
def load_decision_table() -> dict:
    return json.loads(TABLE_PATH.read_text())


def table_row(row_id: str) -> dict:
    return next(r for r in load_decision_table()["rows"] if r["id"] == row_id)


# --------------------------------------------------------------------------- derivation
_GRANT_RE = re.compile(
    r"[^.\n]*(?:authoris|authoriz|authority to|empowered|power to|on our behalf)[^.\n]*(?:order|collect|receive|payment|supply|deliver|sign|act)[^.\n]*\.",
    re.IGNORECASE)
_GRANT_ANY_RE = re.compile(r"[^.\n]*(?:is|are|hereby)\s+(?:authorised|authorized)[^.\n]*\.", re.IGNORECASE)
_NEGATED_AUTHORITY_RE = re.compile(
    r"\b(?:not\s+authoris|not\s+authoriz|no\s+authority|without\s+authority|unauthoris|unauthoriz|"
    r"lacks?\s+authority|ceased?\s+to\s+have\s+authority|not\s+empowered)\b", re.IGNORECASE)


def _positive_grant(text: str):
    """Return a grant match only when the sentence actually grants authority (not a negation)."""
    for rx in (_GRANT_RE, _GRANT_ANY_RE):
        for m in rx.finditer(text):
            sentence = m.group(0)
            if _NEGATED_AUTHORITY_RE.search(sentence):
                continue
            # the broad "on our behalf" alternative must still carry an authorisation cue
            if not re.search(r"authoris|authoriz|empower|power|appoint|on our behalf", sentence, re.IGNORECASE):
                continue
            return m
    return None
_TERMINATION_RE = re.compile(
    r"[^.\n]*(?:has left our service|have left our service|no longer (?:our agent|authorised|authorized|with)|"
    r"stopped working for us|terminat\w+ (?:the |his |her )?authority|revok\w+ (?:the |his |her )?authority|"
    r"not authorised to (?:take orders|collect|receive)|no authority to (?:take orders|collect|receive|act))[^.\n]*\.", re.IGNORECASE)
_NOTICE_RE = re.compile(r"\b(?:please note|important|notice|intimat\w+|inform\w+)\b[^.\n]*(?:left|no longer|not authorised|not authorized|no authority|terminat|revok)[^.\n]*\.", re.IGNORECASE)
_ACK_RE = re.compile(r"\bnoted\b|acknowledg\w+|received your (?:email|letter|notice)", re.IGNORECASE)
_RATIFY_RE = re.compile(
    r"[^.\n]*(?:we (?:hereby )?ratify|confirm (?:the|his|her) (?:act|order|payment)|accept (?:the )?goods|"
    r"kept (?:the|those) goods|used (?:the|those) goods|accepted (?:the )?money|appropriated (?:the )?payment)[^.\n]*\.", re.IGNORECASE)
_SELF_RECEIPT_RE = re.compile(r"\breceipt\b|received (?:from|rs|the sum)|signed\s*:?\s*[A-Z]", re.IGNORECASE)
_DATE_RE = re.compile(r"\b\d{1,2}[ /-][A-Za-z]{3,9}[ /-]\d{2,4}\b|\b\d{1,2}\s+[A-Za-z]+\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}\b")


def _dates_in(text: str) -> list[str]:
    return _DATE_RE.findall(text)


def _date_key(s: str):
    try:
        from ngj.temporal_engine.engine import parse_dates
        ms = parse_dates(s)
        vals = [m.value for m in ms if getattr(m, "value", None)]
        return vals[0] if vals else None
    except (ValueError, TypeError):
        return None


def derive_facts(documents: Any, statements: dict[str, str] | None = None,
                 identity: IdentityResolution | None = None, *, index: ReferenceResolver | None = None) -> AuthorityFacts:
    statements = statements or {}
    idx = index or build_record(documents, statements)
    facts = AuthorityFacts()

    # who are the actor and principal from the identity graph
    actor_ent = principal_ent = None
    if identity is not None:
        for r in identity.relationships:
            if r.kind in ("employee_or_agent_of", "representative_of"):
                a = next((e for e in identity.entities if e.id == r.from_entity), None)
                p = next((e for e in identity.entities if e.id == r.to_entity), None)
                if a and p:
                    actor_ent, principal_ent = a, p
                    break
        b = identity.binding("B")
        if b and b.entity_id:
            b_ent = next((e for e in identity.entities if e.id == b.entity_id), None)
            if actor_ent and b_ent and b_ent.id == actor_ent.id:
                facts.respondent_is_actor = True
            if principal_ent and b_ent and b_ent.id == principal_ent.id:
                facts.respondent_is_principal = True
        facts.actor = actor_ent.name if actor_ent else ""
        facts.principal = principal_ent.name if principal_ent else ""
        # a guarantee is a personal undertaking, not agency
        if "P2" in identity.seeds:
            facts.personal_undertaking = True

    principal_name = facts.principal.lower()
    actor_name = facts.actor.lower()

    notice_doc = None
    dealing_doc = None
    grant_doc = None
    for d in idx.docs:
        if d.kind == "statement":
            continue
        low = d.text.lower()
        is_disputed = d.stance == "disputed"
        if is_disputed and re.search(r"authoris|authoriz|notice|ratif", low):
            facts.disputed_material = True
        # principal-issued authorisation: the document author is the principal (or says "our behalf ... we will")
        grant_m = _positive_grant(d.text)
        if grant_m and (not principal_name or principal_name in low or "on our behalf" in low or "we will pay" in low):
            facts.express_grant = "established"
            facts.express_grant_ev.append(AuthorityEvidence(source=d.ordinal, quote=grant_m.group(0)[:400],
                                                            date=(_dates_in(d.text) or [""])[0]))
            grant_doc = d
        # termination / notice
        term_m = _TERMINATION_RE.search(d.text)
        notice_m = _NOTICE_RE.search(d.text) or term_m
        if term_m and (not principal_name or principal_name in low or "our service" in low or "our agent" in low):
            facts.terminated = "established"
            facts.termination_ev.append(AuthorityEvidence(source=d.ordinal, quote=term_m.group(0)[:400],
                                                          date=(_dates_in(d.text) or [""])[0]))
        if notice_m and re.search(r"\b(?:customer|buyer|all|suppliers?|to [A-Z][a-z]+|dear)\b", low):
            facts.notice_to_third_party = "established"
            facts.notice_ev.append(AuthorityEvidence(source=d.ordinal, quote=notice_m.group(0)[:400],
                                                      date=(_dates_in(d.text) or [""])[0]))
            notice_doc = d
        # ratification (conservative)
        rat_m = _RATIFY_RE.search(d.text)
        if rat_m and (not principal_name or principal_name in low):
            facts.ratification = "established"
        # the dealing/receipt document signed by the actor
        if (_SELF_RECEIPT_RE.search(d.text) and (not actor_name or actor_name in low)
                and (grant_doc is None or d is not grant_doc)):
            facts.self_source_ev.append(AuthorityEvidence(source=d.ordinal, quote=d.text[:400],
                                                          date=(_dates_in(d.text) or [""])[0],
                                                          note="receipt/signature of the actor"))
            if dealing_doc is None:
                dealing_doc = d

    # the actor's own statement claiming authority is a self source
    for side in ("A", "B"):
        st = statements.get(side, "")
        if actor_name and actor_name in st.lower() and re.search(r"authoris|authoriz|on behalf|agent|collect", st, re.IGNORECASE):
            facts.self_source_ev.append(AuthorityEvidence(source=f"statement {side}", quote=st[:400],
                                                          note="party statement about authority"))

    # only-self-source: no principal basis at all and there is an actor receipt/assertion
    facts.only_self_source = (
        facts.express_grant != "established" and facts.implied_course != "established"
        and facts.holding_out != "established" and facts.ratification != "established"
        and bool(facts.self_source_ev))

    # acknowledgment of notice by the third party
    if notice_doc is not None:
        for d in idx.docs:
            if d is notice_doc or d.kind == "statement":
                continue
            if _ACK_RE.search(d.text) and re.search(r"noted|thank|acknowledg", d.text, re.IGNORECASE):
                facts.notice_acknowledged = True
                break
        if not facts.notice_acknowledged:
            facts.notice_acknowledged = bool(_ACK_RE.search(notice_doc.text))

    # dates: notice before dealing?
    if facts.notice_ev:
        facts.notice_date = next((e.date for e in facts.notice_ev if e.date), "")
    if dealing_doc is not None:
        facts.dealing_date = (_dates_in(dealing_doc.text) or [""])[0]
    if facts.notice_date and facts.dealing_date:
        nd, dd = _date_key(facts.notice_date), _date_key(facts.dealing_date)
        if nd and dd:
            facts.notice_before_dealing = nd <= dd
    # explicit textual ordering fallback
    if (facts.notice_before_dealing is None and notice_doc is not None and dealing_doc is not None
            and re.search(r"before (?:the )?dealing|before (?:the )?payment|prior notice|told .* beforehand",
                          " ".join(statements.values()) + " " + " ".join(d.text for d in idx.docs), re.IGNORECASE)):
        facts.notice_before_dealing = True

    # scope: a notice removing collection authority makes collection out of scope
    if facts.notice_to_third_party == "established" and re.search(r"collect|payment|receive", " ".join(e.quote for e in facts.notice_ev), re.IGNORECASE):
        facts.act_within_scope = "not_established"
    elif facts.express_grant == "established":
        facts.act_within_scope = "established"

    if identity is not None:
        facts.notes.extend(identity.review_flags)
    return facts


# --------------------------------------------------------------------------- decision
def decide_authority(f: AuthorityFacts) -> AuthorityAssessment:
    table = load_decision_table()
    rationale: list[dict[str, str]] = []
    open_q: list[str] = []

    def row(row_id: str, **over) -> AuthorityAssessment:
        r = table_row(row_id)
        seeds = dict(over.pop("seeds", {}))
        return AuthorityAssessment(row_id=row_id, title=r["title"], outcome=r["outcome"],
                                   binds_principal=r.get("binds_principal"), authority_kind=row_id,
                                   rationale=rationale or [{"rule": row_id, "explanation": r["explanation"]}],
                                   open_questions=open_q + list(r.get("review", []) if isinstance(r.get("review"), list) else []),
                                   facts=f, table_version=table["version"], seeds=seeds, **over)

    # disputed material on the authority question -> human
    if f.disputed_material and f.express_grant != "established" and f.notice_to_third_party != "established":
        rationale.append({"rule": "AUTH-10", "explanation": "Authority material rests on a disputed document."})
        return row("AUTH-10", p3_status="disputed")

    # personal guarantee / undertaking
    if f.personal_undertaking:
        rationale.append({"rule": "AUTH-01", "explanation": "A personal guarantee or undertaking is independent of agency."})
        return row("AUTH-01", p3_status="inapplicable")

    # respondent is itself the actor and no separate principal: own capacity
    if f.respondent_is_actor and not f.principal:
        return row("AUTH-00", p3_status="inapplicable")

    # 1) ratification is a later affirmation and cures an earlier want of authority (ss.196-197)
    if f.ratification == "established":
        rationale.append({"rule": "AUTH-05", "explanation": "The principal ratified or accepted the benefit (ss.196-197)."})
        return row("AUTH-05", p3_status="established",
                   seeds={"P3": _p3("established", [], "ratification by the principal")})

    # 2) termination + notice before the dealing (the W13/C4 pattern). A later, fresh grant
    #    (dated after the notice) is the only thing that revives actual authority.
    fresh_grant = f.express_grant == "established" and _grant_after_notice(f)
    if (f.notice_to_third_party == "established" and f.notice_before_dealing is not False and not fresh_grant
            and (f.notice_before_dealing is True or f.notice_before_dealing is None)):
        rationale.append({"rule": "AUTH-06",
                          "explanation": "The third party had notice that the actor lacked authority before the dealing; under s.208 the termination is effective against that third party and reliance on holding out is no longer reasonable (s.237)."})
        p3 = _p3("not_established", f.notice_ev, "pre-dealing notice of no authority; the actor's own receipt cannot prove authority")
        n2 = {"id": "N2", "status": "established", "extent": "whole", "contradicted": False,
              "source": f.notice_ev[0].source if f.notice_ev else "",
              "passage": f.notice_ev[0].quote if f.notice_ev else "",
              "why": "admitted pre-dealing notice that the actor lacked authority (s.208)",
              "deterministic": True, "basis": "authority engine AUTH-06"}
        seeds = {"P3": p3, "N2": n2}
        return row("AUTH-06", p3_status="not_established", n2_status="established",
                   payment_to_agent_binds=False, seeds=seeds)

    # 3) principal grant / implied / holding out (positive bases)
    if f.express_grant == "established" and f.act_within_scope != "not_established":
        rationale.append({"rule": "AUTH-02", "explanation": "The principal's own words grant authority covering the act (ss.186-188, 226)."})
        seeds = {"P3": _p3("established", f.express_grant_ev, "express authorisation by the principal")}
        return row("AUTH-02", p3_status="established", seeds=seeds)

    # 4) termination without notice to the third party
    if f.terminated == "established" and f.notice_to_third_party != "established":
        open_q.append("Termination was not shown to be known to the third party; under s.208 prior authority/holding out must be assessed.")
        return row("AUTH-07", p3_status="unknown")

    # 5) holding out / implied course
    if f.holding_out == "established" or f.implied_course == "established":
        rid = "AUTH-04" if f.holding_out == "established" else "AUTH-03"
        return row(rid, p3_status="established",
                   seeds={"P3": _p3("established", [], "principal-side holding out or course of dealing")})

    # 6) only the representative's own source
    if f.only_self_source:
        rationale.append({"rule": "AUTH-08", "explanation": "Authority is asserted only by the actor's own receipt/words; that cannot establish it."})
        open_q.append("Whether the principal's conduct amounts to holding out or ratification.")
        return row("AUTH-08", p3_status="unknown", payment_to_agent_binds=None)

    # 7) no authority shown at all
    if f.terminated == "established" or f.express_grant == "not_established":
        return row("AUTH-09", p3_status="not_established", payment_to_agent_binds=False)

    # 8) cannot tell
    open_q.append("The record does not settle the authority question; preserved for human review.")
    return row("AUTH-08", p3_status="unknown")


def _grant_after_notice(f: AuthorityFacts) -> bool:
    """True only when a grant carries a date strictly later than the notice date."""
    if not f.notice_date:
        return False
    nd = _date_key(f.notice_date)
    if nd is None:
        return False
    for ev in f.express_grant_ev:
        gd = _date_key(ev.date) if ev.date else None
        if gd is not None and gd > nd:
            return True
    return False


def _p3(status: str, ev: list[AuthorityEvidence], why: str) -> dict[str, Any]:
    e = ev[0] if ev else AuthorityEvidence()
    return {"id": "P3", "status": status, "extent": "whole" if status == "established" else "none",
            "contradicted": status == "not_established", "source": e.source, "passage": e.quote,
            "why": why, "deterministic": True, "basis": "authority engine"}


def assess_authority(documents: Any, statements: dict[str, str] | None = None,
                     identity: IdentityResolution | None = None, *,
                     index: ReferenceResolver | None = None) -> AuthorityAssessment:
    idx = index or build_record(documents, statements)
    facts = derive_facts(documents, statements, identity, index=idx)
    return decide_authority(facts)
