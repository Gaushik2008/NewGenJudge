"""Legal Issue Compiler (NewGenJudge 5.0).

Selects and explains the cause(s) of action and the rule template(s), instead of the old
single keyword scorer.  It is deliberately deterministic:

* every candidate gets its score breakdown (matched terms and the State bonus);
* several causes may be present at once (a price claim with a rejection defence; a refund
  with a warranty breach) and are returned as alternatives, with one primary template;
* the relief sought is recorded separately and is **never** turned into a factual condition;
* a legal conclusion ("the respondent is liable") is not a document fact and cannot be used
  to establish an element;
* when no specific template is supported the general template is used, marked provisional
  and escalated for legal review rather than silently presented as the right cause.

The legacy :func:`compile_issue` wrapper in :mod:`ngj.symbolic.engine` keeps its exact
``(rule, provisional)`` return for existing callers and tests.
"""
from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field

# A requested remedy is not a fact the claimant must prove.  These phrases are stripped from
# any text that is later treated as a factual basis for a condition.
RELIEF_CUE_RE = re.compile(
    r"\b(?:prays?|prayer|relief|seeks?|claim(s)?\s+(?:refund|payment|damages|compensation)|"
    r"entitled to|must (?:pay|return|refund)|should (?:pay|return|refund)|order the|decree)\b[^.\n]*", re.IGNORECASE)

# Legal conclusions are not documentary facts either.
CONCLUSION_CUE_RE = re.compile(
    r"\b(?:is|are|was|were)\s+(?:legally\s+)?(?:liable|guilty|at fault|in breach|entitled)\b[^.\n]*", re.IGNORECASE)

# Below this raw score a specific template is treated as a weak match.
WEAK_MATCH = 2
# A State-specific regime (e.g. the Tamil Nadu tenancy deposit rule) governs its own domain in
# that State; the bonus is large enough that repeated generic words in a general template do
# not out-rank the applicable State rule once the State rule has any domain hit. It is gated on
# a hit, so it never promotes a State rule into a dispute outside its domain.
STATE_BONUS = 6


class IssueCandidate(BaseModel):
    rule_id: str
    title: str
    version: int
    score: int
    matched_terms: list[str] = Field(default_factory=list)
    state_bonus: int = 0
    state_applicable: bool = True
    primary: bool = False
    reasons: list[str] = Field(default_factory=list)
    causes: list[str] = Field(default_factory=list)


class IssueCompilation(BaseModel):
    primary_rule_id: str
    primary: dict[str, Any]
    provisional: bool
    escalate: bool
    escalation_reason: str = ""
    candidates: list[IssueCandidate]
    causes_of_action: list[dict[str, Any]]
    issues: list[dict[str, Any]]
    relief_sought: list[str] = Field(default_factory=list)
    relief_excluded_from_facts: bool = True
    selection_log: list[str]

    def legacy(self) -> tuple[dict, bool]:
        return self.primary, self.provisional


def _term_hits(text: str, keywords: list[str]) -> tuple[int, list[str]]:
    hits: list[str] = []
    score = 0
    for w in keywords:
        n = len(re.findall(r"\b" + re.escape(w), text))
        if n:
            score += n
            hits.extend([w] * n)
    return score, sorted(set(hits))


def compile_issues(text: str, state: str | None = None, rules: list[dict] | None = None,
                   *, relief: str | list[str] | None = None,
                   summary: str = "") -> IssueCompilation:
    """Compile the legal issues from the dispute's own words and the State.

    ``relief`` is accepted so callers can pass it, but it is stored separately and is never
    scored as a factual condition.  ``summary`` is scored together with ``text`` (the runner
    already passes title + summary + statements).
    """
    from ngj.symbolic.engine import load_rules

    rules = rules if rules is not None else load_rules()
    low = f"{summary} {text}".lower()
    relief_items = [relief] if isinstance(relief, str) else list(relief or [])

    usable = [r for r in rules if not r["cause_of_action"]["states"] or state in r["cause_of_action"]["states"]]
    general = next(r for r in rules if not r["cause_of_action"]["keywords"])

    candidates: list[IssueCandidate] = []
    for idx, r in enumerate(usable):
        kw = r["cause_of_action"]["keywords"]
        raw, hits = _term_hits(low, kw)
        state_bonus = (STATE_BONUS if r["cause_of_action"]["states"] else 0) * (1 if hits else 0)
        score = raw + state_bonus
        reasons: list[str] = []
        if hits:
            reasons.append("matched terms: " + ", ".join(hits[:12]))
        if state_bonus:
            reasons.append(f"State-specific rule applicable in {state} (+{state_bonus})")
        if not hits and not r["cause_of_action"]["states"]:
            reasons.append("no keyword match")
        causes = _causes_for(r, hits)
        candidates.append(IssueCandidate(rule_id=r["id"], title=r["title"], version=r["version"], score=score,
                                         matched_terms=hits, state_bonus=state_bonus,
                                         state_applicable=not r["cause_of_action"]["states"] or state in r["cause_of_action"]["states"],
                                         reasons=reasons, causes=causes))

    ranked = sorted(candidates, key=lambda c: (c.score, -_rule_index(rules, c.rule_id)), reverse=True)
    positive = [c for c in ranked if c.score > 0]
    log: list[str] = []
    for c in ranked:
        log.append(f"{c.rule_id} v{c.version}: score {c.score} (terms {c.matched_terms[:6]}, state bonus {c.state_bonus})")

    if positive and positive[0].score >= WEAK_MATCH:
        primary_c = positive[0]
        primary_rule = next(r for r in rules if r["id"] == primary_c.rule_id)
        provisional = False
        escalate = False
        escalation_reason = ""
    elif positive:
        # a single weak/ambiguous hit: use it but keep it provisional and flag review
        primary_c = positive[0]
        primary_rule = next(r for r in rules if r["id"] == primary_c.rule_id)
        provisional = True
        escalate = True
        escalation_reason = f"only weak keyword support (score {primary_c.score}) for {primary_c.rule_id}; cause of action needs legal review"
    else:
        primary_c = IssueCandidate(rule_id=general["id"], title=general["title"], version=general["version"],
                                   score=0, reasons=["no specific template matched; general template used"])
        primary_rule = general
        provisional = True
        escalate = True
        escalation_reason = "no specific cause of action matched the dispute words; the general contract template is provisional"

    primary_c.primary = True
    alternatives = [c for c in positive if c.rule_id != primary_c.rule_id and c.score >= WEAK_MATCH]

    causes = _causes_of_action(primary_rule, alternatives, rules)
    issues = _issue_list(primary_rule)

    return IssueCompilation(primary_rule_id=primary_rule["id"], primary=primary_rule, provisional=provisional,
                            escalate=escalate, escalation_reason=escalation_reason,
                            candidates=ranked, causes_of_action=causes, issues=issues,
                            relief_sought=[x for x in relief_items if x], selection_log=log)


def _rule_index(rules: list[dict], rule_id: str) -> int:
    for i, r in enumerate(rules):
        if r["id"] == rule_id:
            return i
    return 10_000


def _causes_for(rule: dict, hits: list[str]) -> list[str]:
    """Human labels for the causes a template can express, grounded in its own keywords."""
    kid = rule["id"]
    mapping = {
        "IN-CIV-DEBT-001": "recovery of a sum due under an agreement (price, fee, invoice, loan)",
        "IN-CIV-REFUND-001": "return of money paid (refund, deposit, advance, cancellation)",
        "IN-CIV-SUPPLY-001": "failure to deliver/perform or defective goods or services",
        "IN-CIV-DELAY-001": "agreed damages for delay or breach",
        "IN-CIV-CONTRACT-000": "general contractual claim",
        "IN-CIV-CONSUMER-001": "consumer complaint for defective goods or deficient service",
        "IN-CIV-DEPOSIT-TN-001": "Tamil Nadu tenancy security-deposit refund",
    }
    return [mapping.get(kid, rule["title"])]


def _causes_of_action(primary: dict, alternatives: list[IssueCandidate], rules: list[dict]) -> list[dict]:
    out = [{
        "rule_id": primary["id"], "title": primary["title"], "primary": True,
        "elements": [e["id"] for e in primary.get("elements", [])],
        "defences": [d["id"] for d in primary.get("defences", [])],
        "procedural": primary.get("procedural", []),
        "remedy_eligibility": primary.get("remedy", {}).get("eligibility", ""),
        "limitation": [p for p in primary.get("procedural", []) if "limitation" in p.lower()],
    }]
    by_id = {r["id"]: r for r in rules}
    for c in alternatives[:3]:
        r = by_id[c.rule_id]
        out.append({"rule_id": r["id"], "title": r["title"], "primary": False, "score": c.score,
                    "elements": [e["id"] for e in r.get("elements", [])],
                    "defences": [d["id"] for d in r.get("defences", [])],
                    "why_alternative": c.reasons})
    return out


def _issue_list(rule: dict) -> list[dict]:
    issues = []
    for e in rule.get("elements", []):
        issues.append({"id": e["id"], "kind": "claimant_element", "question": e["text"], "burden": e["burden"]})
    for d in rule.get("defences", []):
        issues.append({"id": d["id"], "kind": "respondent_defence", "question": d["text"], "burden": d["burden"]})
    for c in rule.get("capacity", []):
        issues.append({"id": c["id"], "kind": "who_is_bound", "question": c["text"], "burden": c["burden"]})
    return issues


def strip_relief_and_conclusions(text: str) -> str:
    """Remove relief prayers and legal-conclusion clauses before factual extraction.

    Used where a party's own submission would otherwise be read as a fact.  The removed text
    is not deleted from the record; callers keep the original and use this only for the
    factual-condition reading.
    """
    text = RELIEF_CUE_RE.sub(" ", text)
    text = CONCLUSION_CUE_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def validate_rule_conditions(rule: dict) -> list[str]:
    """A rule condition must ask for a fact, not the relief or a legal conclusion."""
    problems = []
    forbidden = ("relief sought", "is entitled to relief", "the court should", "is liable to pay",
                 "damages are awarded", "compensation is awarded")
    for x in [*rule.get("elements", []), *rule.get("defences", []), *rule.get("capacity", [])]:
        low = x["text"].lower()
        for bad in forbidden:
            if bad in low:
                problems.append(f"{rule['id']} {x['id']}: condition contains a legal conclusion/relief phrase '{bad}'")
    return problems
