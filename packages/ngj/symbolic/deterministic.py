"""Deterministic review layer (NewGenJudge 5.0).

This is the glue the 5.0 brief asks for between the four deterministic engines and the
symbolic condition table:

* :mod:`ngj.identity.resolver` — who the parties and representatives are, with provenance;
* :mod:`ngj.authority.engine` — whether an actor's act binds the principal (ss.186-188, 208, 237);
* :mod:`ngj.evidence_refs.resolver` — stable reference ids, quotation/source validation and
  unique-match recovery with a log;
* :mod:`ngj.calculation_engine.ledger` — exact money arithmetic and extent reconciliation.

It runs **after** the model readings have been checked and reconciled.  It never calls a model.
Every change it makes to a condition is an audited correction (before/after, source, reason).
It only fills conditions the readers left unresolved, applies the narrow legal source rules the
engines are built for, and corrects an extent label that verified arithmetic contradicts.  A
genuinely disputed or ambiguous question is left for a person, never resolved by a precedence
rule.
"""
from __future__ import annotations

import copy
from decimal import Decimal, InvalidOperation
from typing import Any

from pydantic import BaseModel, Field

from ngj.authority.engine import AuthorityAssessment, assess_authority
from ngj.calculation_engine.ledger import (
    D,
    ExtentCheck,
    check_extent,
    extract_money_facts,
)
from ngj.evidence_refs.resolver import ReferenceResolver, build_record
from ngj.identity.resolver import IdentityResolution, resolve_identity
from ngj.symbolic.engine import conditions, evaluate

DEDUCTION_HEADS = {"rent", "repairs", "damages", "deduction"}
PAYMENT_HEADS = {"payment"}
BASE_HEADS = {"deposit", "advance"}


class Correction(BaseModel):
    condition: str
    field: str
    before: Any = None
    after: Any = None
    reason: str
    source: str = ""
    kind: str = "seed"


class DeterministicReview(BaseModel):
    identity: dict[str, Any] = Field(default_factory=dict)
    authority: dict[str, Any] = Field(default_factory=dict)
    references: dict[str, Any] = Field(default_factory=dict)
    reference_log: list[dict[str, Any]] = Field(default_factory=list)
    remedy: dict[str, Any] | None = None
    extent_checks: list[dict[str, Any]] = Field(default_factory=list)
    corrections: list[Correction] = Field(default_factory=list)
    seeds_applied: list[str] = Field(default_factory=list)
    evaluation: dict[str, Any] = Field(default_factory=dict)
    table: dict[str, Any] = Field(default_factory=dict)
    review_flags: list[str] = Field(default_factory=list)

    def audit(self) -> list[dict[str, Any]]:
        return [c.model_dump() for c in self.corrections]


def _condition_ids(rule: dict) -> set[str]:
    return {x["id"] for x in conditions(rule)}


def _to_legacy(index: ReferenceResolver, src: str) -> str:
    """The symbolic table's `source` field uses legacy refs ('#3', 'statement B'); map stable ids to them."""
    if not src:
        return src
    d = index.resolve_doc_id(src)
    if d is not None:
        return d.legacy_ref or d.ordinal
    return src


def _normalize_seed_sources(index: ReferenceResolver, seeds: dict[str, dict]) -> None:
    for seed in seeds.values():
        if seed.get("source"):
            seed["source"] = _to_legacy(index, seed["source"])


def _merge_seed(st: dict[str, dict], cid: str, seed: dict, corrections: list[Correction],
                allowed: set[str], *, allow_downgrade: bool = False) -> bool:
    if cid not in allowed or cid not in st:
        return False
    cur = st[cid]
    new_status = seed.get("status", "established")
    if cur.get("status") == "established" and not allow_downgrade:
        return False
    if cur.get("contradicted") and not allow_downgrade:
        return False
    before = {k: cur.get(k) for k in ("status", "extent", "contradicted", "source", "passage")}
    cur["status"] = new_status
    cur["extent"] = seed.get("extent", "whole" if new_status == "established" else "none")
    cur["contradicted"] = bool(seed.get("contradicted", new_status != "established" and seed.get("contradicted")))
    if seed.get("source"):
        cur["source"] = seed["source"]
    if seed.get("passage"):
        cur["passage"] = seed["passage"]
    cur["why"] = seed.get("why", cur.get("why", ""))
    cur["deterministic"] = True
    cur["basis"] = seed.get("basis", "")
    cur["note"] = (cur.get("note", "") + "; " if cur.get("note") else "") + seed.get("why", "set by the deterministic layer")
    after = {k: cur.get(k) for k in ("status", "extent", "contradicted", "source", "passage")}
    corrections.append(Correction(condition=cid, field="condition", before=before, after=after,
                                  reason=seed.get("why", ""), source=seed.get("source", ""),
                                  kind="authority" if "authority" in seed.get("basis", "") else "identity"))
    return True


def _apply_identity(st, identity: IdentityResolution, corrections, allowed) -> list[str]:
    applied = []
    for cid, seed in identity.seeds.items():
        if _merge_seed(st, cid, seed, corrections, allowed):
            applied.append(cid)
    return applied


def _apply_authority(rule: dict, st, authority: AuthorityAssessment, corrections, allowed,
                     index: ReferenceResolver | None = None) -> list[str]:
    applied = []
    # upgrades / notice seed
    for cid, seed in authority.seeds.items():
        # AUTH-06 P3 is a downgrade of an established self-sourced authority reading
        downgrade = authority.row_id in ("AUTH-06", "AUTH-09", "AUTH-11") and cid == "P3"
        if _merge_seed(st, cid, seed, corrections, allowed, allow_downgrade=downgrade):
            applied.append(cid)
    # authority-sensitive payment element (e.g. REFUND E1): a receipt that does not bind the principal
    if authority.payment_to_agent_binds is False and authority.row_id in ("AUTH-06", "AUTH-09", "AUTH-11"):
        for cid in allowed:
            cond = next((x for x in conditions(rule) if x["id"] == cid), None)
            if not cond or (not cond.get("authority_sensitive") and "receipt binds" not in cond.get("text", "")):
                continue
            cur = st.get(cid)
            if cur and cur.get("status") == "established" and not cur.get("contradicted"):
                before = {k: cur.get(k) for k in ("status", "contradicted", "note")}
                cur["status"] = "not_established"
                cur["contradicted"] = True
                cur["deterministic"] = True
                cur["note"] = (cur.get("note", "") + "; " if cur.get("note") else "") + (
                    "the payment was made to a person whose receipt does not bind the respondent after notice "
                    "(authority engine " + authority.row_id + ", Contract Act s.208)")
                src0 = authority.facts.notice_ev[0].source if authority.facts.notice_ev else ""
                corrections.append(Correction(condition=cid, field="authority_sensitive_element", before=before,
                                              after={"status": cur["status"], "contradicted": True},
                                              reason="payment to a former/unauthorised agent does not bind the principal",
                                              source=_to_legacy(index, src0) if index is not None else src0,
                                              kind="authority"))
                applied.append(cid)
    return applied


def _attach_references(st, index: ReferenceResolver, corrections) -> tuple[dict, list[dict]]:
    refs: dict[str, Any] = {}
    log: list[dict] = []
    for cid, cur in st.items():
        quote = (cur.get("passage") or "").strip()
        if not quote or cur.get("status") not in ("established", "disputed") and not cur.get("contradicted"):
            continue
        ref = index.resolve({"quote": quote, "source": cur.get("source", ""), "doc_ref": cur.get("source", "")})
        refs[cid] = ref.model_dump()
        entry = ref.log_entry()
        entry["condition"] = cid
        log.append(entry)
        if ref.status == "recovered_wrong_document" and ref.recovery:
            corrections.append(Correction(condition=cid, field="reference", before=cur.get("source"),
                                          after=ref.recovery.get("to_legacy") or ref.recovery.get("to"),
                                          reason="quoted passage uniquely matched another document; reference recovered and logged",
                                          source=ref.match.ordinal if ref.match else "", kind="reference_recovery"))
            cur["reference"] = ref.model_dump()
    return refs, log


def _base_amount(rule: dict, documents: dict[int, dict], case_amount: str | None) -> Decimal | None:
    if case_amount:
        try:
            return D(case_amount)
        except (InvalidOperation, ValueError):
            case_amount = None  # fall through to the amounts in the record
    # a deposit/advance fact in an admitted document
    for doc in documents.values():
        if doc.get("stance") == "disputed":
            continue
        for f in extract_money_facts(doc.get("text", "")):
            if f.head in BASE_HEADS:
                return f.amount
    return None


def _apply_remedy(rule: dict, st: dict[str, dict], documents: dict[int, dict], case_amount: str | None,
                  corrections) -> tuple[dict | None, list[ExtentCheck]]:
    """Reconcile established defence extents against the money arithmetic in their source documents."""
    base = _base_amount(rule, documents, case_amount)
    checks: list[ExtentCheck] = []
    if base is None:
        return None, checks
    for x in rule.get("defences", []):
        cid = x["id"]
        cur = st.get(cid)
        if not cur or cur.get("status") != "established":
            continue
        source = cur.get("source", "")
        doc = None
        if source.startswith("#"):
            try:
                doc = documents.get(int(source[1:]))
            except ValueError:
                doc = None
        text = (doc or {}).get("text", "") or cur.get("passage", "")
        facts = extract_money_facts(text, source=source)
        covered = sum((f.amount for f in facts if f.head in DEDUCTION_HEADS | PAYMENT_HEADS), Decimal("0.00"))
        if covered <= 0:
            # fall back to amounts in the passage itself
            pf = extract_money_facts(cur.get("passage", ""))
            covered = sum((f.amount for f in pf if f.head in DEDUCTION_HEADS | PAYMENT_HEADS), Decimal("0.00"))
        if covered <= 0:
            continue
        chk = check_extent(cid, cur.get("extent", "none"), covered, base,
                           note=f"covered {covered} against claim/deposit base {base}")
        checks.append(chk)
        if not chk.consistent:
            before = cur.get("extent")
            cur["extent"] = chk.arithmetic_extent
            cur["deterministic"] = True
            cur["extent_check"] = chk.model_dump(mode="json")
            corrections.append(Correction(condition=cid, field="extent", before=before,
                                          after=chk.arithmetic_extent,
                                          reason=f"verified arithmetic: {chk.note}", kind="remedy"))
    remedy = None
    # build a deposit/refund ledger when the record has a base and deduction facts
    try:
        remedy = _deposit_ledger(rule, st, documents, base)
    except (ValueError, TypeError, KeyError, InvalidOperation):
        remedy = None
    return remedy, checks


def _deposit_ledger(rule: dict, st: dict[str, dict], documents: dict[int, dict], base: Decimal) -> dict | None:
    from ngj.calculation_engine.ledger import RemedyLedger
    rid = rule["id"]
    if "DEPOSIT" not in rid and "REFUND" not in rid:
        return None
    led = RemedyLedger()
    led.refund_base("deposit", base)
    added = False
    for x in rule.get("defences", []):
        cid = x["id"]
        cur = st.get(cid, {})
        if cur.get("status") != "established":
            continue
        source = cur.get("source", "")
        doc = documents.get(int(source[1:])) if source.startswith("#") else None
        text = (doc or {}).get("text", "")
        for f in extract_money_facts(text, source=source):
            if f.head in DEDUCTION_HEADS:
                permitted = True  # the defence condition is established, so the rule's permission is met on the table
                led.deduction(f.head, f.amount, status="established", permitted=permitted, source=source,
                              quote=f.sentence)
                added = True
    if not added:
        return None
    return led.compute_refund().to_dict()


def deterministic_review(rule: dict, st: dict[str, dict], documents: dict[int, dict],
                         statements: dict[str, str] | None = None, *, context: str = "",
                         relief: dict[str, str] | None = None, case_amount: str | None = None,
                         index: ReferenceResolver | None = None) -> DeterministicReview:
    """Run all four deterministic engines over one evaluated table and return the corrected table + audit."""
    statements = statements or {}
    allowed = _condition_ids(rule)
    st = copy.deepcopy(st)
    corrections: list[Correction] = []

    idx = index or build_record(documents, statements)
    identity = resolve_identity(documents, statements, context=context, relief=relief or {}, index=idx)
    authority = assess_authority(documents, statements, identity, index=idx)
    _normalize_seed_sources(idx, identity.seeds)
    _normalize_seed_sources(idx, authority.seeds)

    seeds = _apply_identity(st, identity, corrections, allowed)
    seeds += _apply_authority(rule, st, authority, corrections, allowed, idx)
    refs, ref_log = _attach_references(st, idx, corrections)
    remedy, extent_checks = _apply_remedy(rule, st, documents, case_amount, corrections)

    evaluation = evaluate(rule, st)
    flags = list(identity.review_flags) + authority.open_questions
    if authority.row_id == "AUTH-10":
        flags.append("authority material disputed: referred for human review")

    return DeterministicReview(
        identity=identity.model_dump(mode="json"),
        authority=authority.model_dump(mode="json"),
        references=refs,
        reference_log=ref_log,
        remedy=remedy,
        extent_checks=[c.model_dump(mode="json") for c in extent_checks],
        corrections=corrections,
        seeds_applied=sorted(set(seeds)),
        evaluation=evaluation,
        table=st,
        review_flags=flags,
    )
