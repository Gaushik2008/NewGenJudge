"""Deterministic replies for MockProvider, built only from the structured context.

This is plumbing for tests and offline demos: it exercises every stage with repeatable output.
It is extractive (it re-uses the parties' own words and the retrieved law) and applies simple
fixed rules. It is not legal reasoning, and proceedings run with it are labelled mock.
"""
import re

ISSUE_TEMPLATES = {
    "consumer": ["Was the product or service defective or deficient?", "Is the complainant entitled to a refund, replacement or other relief?"],
    "rental": ["What did the agreement provide about the deposit and deductions?", "Were the deductions made from the deposit justified?"],
    "money_recovery": ["Was there an agreement to pay the amount claimed?", "Has the amount been paid in whole or part?"],
    "contract": ["What were the agreed terms?", "Did either party fail to perform what was agreed?"],
}


def _first_sentences(text: str, n: int = 2) -> str:
    return " ".join(re.split(r"(?<=[.!?])\s+", text.strip())[:n])[:600]


def _own(view: dict, side: str) -> tuple[str, list[int]]:
    text = " ".join(s["text"] for s in view["statements"] if s["side"] == side and not s["confidential_to_own_side"])
    citable = set(view["citable_evidence_ids"])
    return text, [e["id"] for e in view["evidence"] if e["side"] == side and e["id"] in citable]


def _law(research: dict) -> tuple[list[dict], list[dict]]:
    statutes = [{"act_key": s["act_key"], "number": s["number"]} for s in research["statutes"][:1]]
    judgments = [{"key": j["key"], "scr_page": j["scr_page"]} for j in research["judgments"][:1]]
    return statutes, judgments


def _point(issue_id, claim, evidence, research, weaknesses=(), opposing=()):
    statutes, judgments = _law(research)
    return {"issue_id": issue_id, "claim": claim or "No statement was provided for this side.",
            "basis": "evidence" if evidence else "allegation", "evidence_ids": evidence,
            "opposing_evidence_ids": list(opposing), "statutes": statutes, "judgments": judgments,
            "reasoning": "[MOCK] Restates the party's own account and attaches the retrieved law; no legal reasoning was performed.",
            "weaknesses": list(weaknesses), "uncertainty": "medium" if evidence else "high"}


def default_script(agent: str, schema, ctx: dict) -> dict:
    name, view = schema.__name__, ctx.get("view", {})
    issues = ctx.get("issues", [])
    research = ctx.get("research", {"statutes": [], "judgments": []})
    side = ctx.get("side")
    other = "B" if side == "A" else "A"
    if name == "Issues":
        qs = ISSUE_TEMPLATES.get(view["case"]["category"], ["What obligations did each party have?", "Were they met?"])
        return {"issues": [{"id": f"I{i}", "question": q, "elements": []} for i, q in enumerate(qs, 1)]}
    if name == "Facts":
        facts = []
        for e in view["evidence"]:
            stance = e["other_side_stance"]
            facts.append({"statement": f"Document '{e['title']}' was submitted by Party {e['side']}.",
                          "evidence_ids": [e["id"]],
                          "status": "admitted" if stance == "admitted" else "disputed" if stance == "disputed"
                          else f"alleged_by_{e['side'].lower()}"})
        sides = {s["side"] for s in view["statements"]}
        missing = [f"Party {s} has submitted no documents." for s in "AB"
                   if s in sides and not any(e["side"] == s for e in view["evidence"])]
        return {"facts": facts, "contradictions": [], "missing_evidence": missing}
    if name == "Opening":
        text, evidence = _own(view, side)
        weak = [] if evidence else ["No document supports this account."]
        return {"position": _first_sentences(text, 3) or f"Party {side} has made no statement.",
                "requested_resolution": next((s["relief_sought"] for s in view["statements"]
                                              if s["side"] == side and s["relief_sought"]), "Not stated."),
                "points": [_point(i["id"], _first_sentences(text), evidence, research, weak) for i in issues],
                "known_weaknesses": weak, "adverse_authorities": []}
    if name == "Challenges" and schema.__module__ != "ngj.symbolic.engine":      # the debate's challenge round; the symbolic advocates are answered below
        _, evidence = _own(view, side)
        out = []
        for a in ctx.get("targets", []):
            if not a["refs"]["evidence_ids"]:
                out.append({"target_argument_id": a["ref"], "ground": "unsupported_fact",
                            "point": _point(a["issue_id"], f"Advocate {other}'s point {a['ref']} cites no evidence.",
                                            evidence, research)})
            elif evidence:
                out.append({"target_argument_id": a["ref"], "ground": "contradictory_evidence",
                            "point": _point(a["issue_id"], f"Party {side}'s documents give a different account from {a['ref']}.",
                                            evidence, research, opposing=a["refs"]["evidence_ids"])})
        return {"challenges": out[:6]}
    if name == "Rebuttals":
        _, evidence = _own(view, side)
        out = []
        for c in ctx.get("targets", []):
            conceded = c["ground"] == "unsupported_fact" and not evidence
            out.append({"challenge_id": c["ref"], "outcome": "conceded" if conceded else "refuted" if evidence else "unresolved",
                        "point": _point(c["issue_id"], "The point is not supported by any document and is conceded." if conceded
                                        else f"Party {side} maintains its account in answer to {c['ref']}.", evidence, research)})
        return {"rebuttals": out[:8]}
    if name == "Questions":
        qs = [{"to_side": s, "issue_id": issues[0]["id"] if issues else "I1",
               "question": "Which document, if any, shows what was agreed and when?",
               "why": "No document from this party addresses the agreement."}
              for s in "AB" if not any(e["side"] == s for e in view["evidence"])
              and any(st["side"] == s for st in view["statements"])]
        return {"questions": qs}
    if name == "Closing":
        text, evidence = _own(view, side)
        return {"summary": _first_sentences(text, 3) or f"Party {side} made no statement.",
                "concessions": [a["claim"] for a in ctx.get("own_arguments", []) if a["outcome"] == "conceded"],
                "disputed_facts": [], "requested_resolution": "As stated in the opening.",
                "uncertainty": "medium" if evidence else "high"}
    if name == "Assessment":
        citable = set(view["citable_evidence_ids"])
        by_side = {s: [e["id"] for e in view["evidence"] if e["side"] == s and e["id"] in citable] for s in "AB"}
        disputed = {e["id"] for e in view["evidence"] if e["other_side_stance"] == "disputed"}
        findings = []
        for i in issues:
            a, b = [x for x in by_side["A"] if x not in disputed], [x for x in by_side["B"] if x not in disputed]
            state = ("both_partially_supported" if a and b else "a_better_supported" if a
                     else "b_better_supported" if b else "insufficient_evidence")
            statutes, judgments = _law(research) if state != "insufficient_evidence" else ([], [])
            relied = " ".join(_first_sentences(e["text"], 3) for e in view["evidence"] if e["id"] in a + b)[:900]
            text = {e["id"]: e["text"] for e in view["evidence"]}

            def facts(ids, side, text=text):   # fixed rule: a document is read as helping the party who filed it
                return [{"evidence_id": i, "passage": _first_sentences(text[i], 1)[:300], "actor": side, "favours": side} for i in ids]
            elements = ([{"element": "Party A's account is shown by an undisputed document", "burden_on": "A", "status": "established",
                          "facts": facts(a, "A")}] if a else
                        [{"element": "Party A's account is shown by an undisputed document", "burden_on": "A", "status": "not_shown"}]) + \
                       ([{"element": "Party B's account is shown by an undisputed document", "burden_on": "B", "status": "established",
                          "facts": facts(b, "B")}] if b else [])
            findings.append({"issue_id": i["id"], "state": state, "elements": elements, "evidence_ids": a + b, "statutes": statutes,
                             "judgments": judgments, "argument_ids": [],
                             "reasoning": "[MOCK] Fixed rule: a side is treated as supported on an issue when it has "
                                          "undisputed documents and the other side has none. No legal reasoning was "
                                          f"performed. The documents say: {relied}",
                             "burden": "", "unresolved": [] if a or b else ["No undisputed document addresses this issue."]})
        return {"findings": findings, "settlement_may_help": True,
                "recommendation": "[MOCK] This run used the deterministic mock provider and is not an assessment."}
    if name == "Attributions":   # the same fixed rule, applied without seeing the assessor's answer
        side = {e["id"]: e["side"] for e in view["evidence"]}
        return {"items": [{"fact_id": f["fact_id"], "favours": side.get(f["evidence_id"], "neither")} for f in ctx.get("facts", [])]}
    if name == "Repairs":
        _, evidence = _own(view, side)
        return {"repairs": [{"index": b["index"], "evidence_ids": evidence, "unsupported": not evidence} for b in ctx.get("bare", [])]}
    if name == "StressTest":
        return {"items": [{"issue_id": f["issue_id"], "hidden_assumptions": ["That the documents are genuine."],
                           "strongest_counter": "The documents relied on have not been admitted by the other side.",
                           "verdict": "holds" if f["state"] == "insufficient_evidence" else "weakened"}
                          for f in ctx.get("findings", [])]}
    if name == "Review":
        return {"outcome": "more_evidence_required" if ctx.get("new_evidence") else "maintained",
                "reasons": ["[MOCK] Fixed rule: maintained unless new evidence was offered."], "changed_findings": []}
    if name == "ElementReadings":   # the mock agrees with the burden it is given and reads every passage as showing its element
        return {"facts": [{"fact_id": f["fact_id"], "shows": "true"} for f in ctx.get("facts", [])],
                "elements": [{"element_id": k, "needed_by": v} for k, v in ctx.get("burden", {}).items()]}
    if name in ("ConditionReadings", "ElementReview"):      # the mock cannot read: every condition is unknown
        r = ctx["rule"]
        return {"items": [{"id": x["id"], "status": "unknown", "extent": "none"} for x in [*r.get("capacity", []), *r["elements"], *r["defences"]]]}
    if name == "Challenges":       # the mock advocate raises nothing
        return {"items": [], "adverse": []}
    if name == "Expansion":
        return {}
    if name == "Reading":    # the mock cannot read: it never calls a claim supported
        return {"classification": "requires_human_review", "uncertainty": "[MOCK] no semantic reading was made"}
    raise KeyError(f"mock has no script for {name}")
