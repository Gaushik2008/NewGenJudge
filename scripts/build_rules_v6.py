"""Build rule library v6 from the frozen v5 library (NewGenJudge 5.0).

v6 incorporates the root-cause corrections from the stage-1 validation and the W13/F14/F03/F16
failure analysis:

* P3 (authority) is rewritten so a representative's own receipt/assertion cannot establish
  authority; authority must come from the principal (ss.186-188, 237).
* P5 records the case where who is bound is not genuinely in issue because the respondent's
  own words/documents/conduct admit the dealing (the F14 shop-name problem), while keeping the
  legal form of a trading name and an owner's personal obligation separate.
* N2 is grounded in s.208 (notice of termination is effective against a third person once known).
* DEBT gains a sale-of-goods rejection defence (ss.41-43, 55) and sale/consignment vocabulary
  so F03 is no longer forced onto the general template.
* Money rules carry explicit arithmetic descriptors consumed by the deterministic remedy engine.
* Every rule carries the full v6 metadata: statutory basis with section titles, burden map,
  relevant (provisional) precedents, unresolved legal questions and review status.

The output is legal_data/rules/civil-rules-v6.json. v1-v5 are never modified. v6 remains
PROVISIONAL and is not promoted to a validated default by this script (see library.json).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "legal_data" / "rules"
STATUTES = ROOT / "legal_data" / "statutes"

FORBIDDEN_IN_CONDITIONS = ("relief", "is liable", "damages are", "compensation is")


def load_json(p: Path):
    return json.loads(p.read_text())


def section_titles() -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    for f in STATUTES.glob("*.json"):
        act = load_json(f)
        key = act.get("key") or f.stem
        for p in act.get("provisions", []):
            out[(key, str(p.get("number")))] = (p.get("title") or "").strip()
    return out


def precedents_for(auth: dict, rule_id: str, cap: int = 6) -> list[dict]:
    entry = auth.get("rules", {}).get(rule_id, {})
    out: list[dict] = []
    seen: set[str] = set()
    for prov, v in entry.get("provisions", {}).items():
        for c in v.get("candidates", []):
            key = c.get("key") or c.get("citation") or ""
            if key in seen:
                continue
            seen.add(key)
            out.append({
                "key": key,
                "title": c.get("title", ""),
                "citation": c.get("citation", ""),
                "court": c.get("court", ""),
                "decided": c.get("decided", ""),
                "names_provision": prov,
                "authority_status": (c.get("authority") or {}).get("status", ""),
                "subsequent_treatment": (c.get("subsequent_treatment") or {}).get("status", ""),
                "passages": [x.get("passage_id") for x in c.get("paragraphs_naming_the_section", [])][:4],
                "status": "candidate: names the section; cue-classified; not reviewed, not applied",
            })
            if len(out) >= cap:
                return out
    return out


def statutory_basis(rule: dict, titles: dict[tuple[str, str], str]) -> list[dict]:
    basis = []
    for p in rule.get("provisions", []):
        key, num = p["act_key"], str(p["number"])
        basis.append({"act_key": key, "section": num, "title": titles.get((key, num), ""),
                      "role": "provision cited by the template; applicability to the dispute is a legal question"})
    return basis


def burden_map(rule: dict) -> dict[str, str]:
    m = {}
    for x in [*rule.get("capacity", []), *rule.get("elements", []), *rule.get("defences", [])]:
        m[x["id"]] = x["burden"]
    return m


def validate_conditions(rule: dict) -> None:
    for x in [*rule.get("elements", []), *rule.get("defences", []), *rule.get("capacity", [])]:
        low = x["text"].lower()
        for bad in FORBIDDEN_IN_CONDITIONS:
            assert bad not in low, f"{rule['id']} {x['id']} contains forbidden phrase {bad!r}"


def main() -> None:
    v5 = load_json(RULES / "civil-rules-v5.json")
    titles = section_titles()
    auth = load_json(RULES / "authorities-v1.json")
    lib = json.loads(json.dumps(v5))  # deep copy

    lib["version"] = 6
    lib["status"] = ("PROVISIONAL. Machine-drafted v6 incorporating the identity, authority, evidence-reference "
                     "and remedy corrections. No rule has been reviewed by a lawyer; none is authoritative law; "
                     "scripted tests do not validate the law.")
    lib["lifecycle"] = "candidate_unvalidated"
    lib["based_on"] = 5
    lib["known_v5_defect"] = (
        "v5's P3 did not say whose document must show authority, so a reader could treat a representative's own "
        "receipt as proof of authority (W13 wrong-side on one run in six). v5 also blocked F14 because no document "
        "tied the respondent to a shop's trading name even though capacity was never disputed. v6 corrects the "
        "wording and adds P5; the corrections remain provisional pending lawyer review and a frozen hosted validation.")
    lib["changes"] = (
        "v6 foundational corrections: (1) P3 requires a PRINCIPAL source for authority and states the self-source "
        "rule; (2) new P5 treats counterparty identity as admitted where the respondent's own words/documents/conduct "
        "treat the dealing as its own and no identity denial is made, while keeping trading-name legal form separate; "
        "(3) N2 grounded in Contract Act s.208 with third-party knowledge/acknowledgment; (4) DEBT gains a sale-of-goods "
        "rejection defence (D3, ss.41-43/55) and consignment/inspection vocabulary so a price claim with a rejected "
        "lot is not forced onto the general template; (5) money rules carry arithmetic descriptors for the deterministic "
        "remedy engine (exact Decimal, set-off cap, multi-line claims, extent reconciliation); (6) every rule carries "
        "statutory_basis with section titles, burden_assignments, relevant_precedents, unresolved_legal_questions and "
        "review_status. The identity resolver (ngj.identity), authority engine (ngj.authority + "
        "authority-decision-table-v1.json), evidence reference resolver (ngj.evidence_refs) and remedy ledger "
        "(ngj.calculation_engine.ledger) implement the same corrections deterministically.")

    unresolved_common = [
        "All rules are machine drafts and require review by a qualified Indian lawyer before consequential use.",
        "Limitation periods under the Limitation Act, 1963 are not computed except the consumer two-year period.",
        "Whether a clause is a penalty or reasonable compensation under s.74 is for the fact-finder.",
        "The legal form of a trading name (proprietorship, partnership, company) and an owner's personal obligation are not finally determined.",
    ]

    for rule in lib["rules"]:
        rid = rule["id"]

        if rule.get("kind") == "capacity":
            rule["version"] = 5
            # rewrite P3
            for p in rule["any_of"]:
                if p["id"] == "P3":
                    p["text"] = (
                        "The respondent is bound by what its agent or representative did: a document or statement OF "
                        "THE RESPONDENT ITSELF (an authorisation or appointment, its own acknowledgement of the "
                        "dealing, its acceptance of the goods or money, a principal-side course of dealing, or a "
                        "holding-out by the respondent) shows that the person who dealt had its actual, implied or "
                        "apparent authority. A receipt, order or message signed only by the representative himself "
                        "does not show his authority; his own assertion is not a principal source (Contract Act "
                        "ss.186-188, 237).")
                if p["id"] == "P4":
                    p["text"] = (
                        "The respondent's own statement or document treats the dealing with the claimant as the "
                        "respondent's own (it speaks of itself as having sold, supplied, lent, let, employed, serviced "
                        "or been paid) and does not say that the respondent acted for someone else")
            # add P5 if absent
            if not any(p["id"] == "P5" for p in rule["any_of"]):
                rule["any_of"].append({
                    "id": "P5",
                    "text": (
                        "Who is bound is not genuinely in issue: the respondent's own statement, documents or conduct "
                        "treat the dealing as its own (it sells, supplies, lets, services or defends the transaction "
                        "on the merits) and it nowhere asserts that another person contracted or that the actor lacked "
                        "authority. The counterparty is then treated as admitted for this proceeding; the legal form "
                        "of a trading name and any owner's personal obligation remain separate questions"),
                    "burden": "claimant",
                })
            # refine N2
            for n in rule.get("answers", []):
                if n["id"] == "N2":
                    n["text"] = (
                        "An admitted document shows that, before the dealing relied on, the claimant had actual notice "
                        "that the actor had no authority to act for the respondent (a withdrawal, termination or "
                        "warning, including one the claimant acknowledged). Under Contract Act s.208 the termination "
                        "is effective against a third person once it becomes known to that person, and such notice "
                        "negates reasonable reliance on earlier holding out (s.237)")
            rule["notes"] = [
                "Section 230: a disclosed agent is not personally bound absent a contract to that effect; its three presumptions are not evaluated.",
                "An employee or director ordering for a named company is not thereby personally liable, nor immune: P2 asks whether they personally undertook the obligation.",
                "A pretended/unauthorised agent may be personally liable to the misled third party (s.235); that is a claim against the actor, not the principal.",
                "N1 answers P1; N2 answers P3. A personal undertaking (P2) is not defeated by N1/N2. P4 and P5 rest on the respondent's own admission or conduct, never the claimant's statement alone.",
                "SELF-SOURCE RULE (v6): the representative's own receipt, signature or assertion cannot establish authority; authority must originate with the principal (ss.186-188, 237) or a later ratification (ss.196-197).",
                "NOTICE RULE (v6, s.208): termination is effective against a third person only once known to them; a pre-dealing written notice the third party acknowledged defeats later reliance on the former agent's authority, subject to ratification or a fresh grant.",
                "TRADING-NAME RULE (v6): a shop or business name on an invoice identifies the trading entity but does not by itself prove who owns it; where the respondent's own conduct admits the dealing, identity as counterparty is treated as admitted (P5) while the owner's personal obligation stays open.",
            ]
            rule["not_formalised"] = [
                "apparent authority on genuinely disputed principal conduct (s.237) where no notice was given",
                "liability of a pretended agent to the person misled (s.235) as a separate claim",
                "lifting the corporate veil",
                "the s.230 presumptions (merchant abroad, undisclosed principal, principal cannot be sued)",
                "constructive versus actual notice of termination; the exact scope removed (orders versus cash collection)",
            ]
            rule["authority_decision_table"] = "legal_data/rules/authority-decision-table-v1.json"
            rule["identity_resolver"] = "ngj.identity.resolver"
            rule["authority_engine"] = "ngj.authority.engine"
            rule["unresolved_legal_questions"] = [
                "Whether silence in pleadings amounts to admission under CPC Order VIII Rule 5 is not decided; P5 rests on positive conduct/merits defence, not silence alone.",
                "Whether cash collection is within the usual scope of a sales role in a particular trade is a factual/usage question.",
                "Whether retention of a benefit with knowledge is ratification (ss.196-197) on the specific facts.",
            ] + unresolved_common
            rule["relevant_precedents"] = precedents_for(auth, rid)
            rule["statutory_basis"] = statutory_basis(rule, titles)
            rule["burden_assignments"] = burden_map(rule)
            rule["review_status"] = rule["legal_review_status"]
            rule["rule_id"] = rid
            validate_conditions(rule)
            continue

        # ---- templates ----
        rule["rule_id"] = rid
        rule["statutory_basis"] = statutory_basis(rule, titles)
        rule["burden_assignments"] = burden_map(rule)
        rule["relevant_precedents"] = precedents_for(auth, rid)
        rule["review_status"] = rule["legal_review_status"]
        rule["unresolved_legal_questions"] = list(dict.fromkeys([*rule.get("not_formalised", []), *unresolved_common]))

        if rid == "IN-CIV-DEBT-001":
            rule["version"] = 3
            kws = rule["cause_of_action"]["keywords"]
            for w in ("purchase order", "consignment", "goods sold", "accepted the goods", "payment for",
                      "lot", "lots", "inspection", "rejected", "sale of goods", "supplied goods", "delivery of goods"):
                if w not in kws:
                    kws.append(w)
            if not any(d["id"] == "D3" for d in rule["defences"]):
                rule["defences"].append({
                    "id": "D3",
                    "text": ("The buyer lawfully rejected the goods or a distinct part or consignment under an agreed "
                             "inspection or rejection clause, or under the Sale of Goods Act, 1930 (examination s.41, "
                             "acceptance s.42, rejected goods s.43), within the time and in the manner agreed, and the "
                             "rejected part was not accepted; no price is due for that part, while any accepted part "
                             "remains payable (price action s.55)"),
                    "burden": "respondent",
                })
            for p in ({"act_key": "sale-of-goods-act-1930", "number": n} for n in ("41", "42", "43", "55")):
                if p not in rule["provisions"]:
                    rule["provisions"].append(p)
            rule["remedy"]["arithmetic"] = {
                "type": "multi_line_claim",
                "claim_lines": "each accepted/due line (invoice, lot, consignment, milestone); a validly rejected line is excluded",
                "payments": "sum of verified payments and permitted set-offs",
                "formula": "sum(payable claim lines) - verified payments - established permitted set-offs",
                "engine": "ngj.calculation_engine.ledger.RemedyLedger.compute_debt",
            }
        elif rid == "IN-CIV-REFUND-001":
            rule["version"] = 3
            for e in rule["elements"]:
                if e["id"] == "E1":
                    e["authority_sensitive"] = True
                    e["authority_note"] = ("A payment to a representative counts as payment to the respondent only if "
                                           "the representative's receipt binds the respondent (actual/apparent "
                                           "authority, ratification, or no effective notice); see authority engine.")
            rule["remedy"]["arithmetic"] = {
                "type": "refund",
                "base": "amount paid (deposit, advance, booking amount)",
                "formula": "base - amounts already returned - established deductions the agreement permits",
                "floor": 0,
                "excess_not_awarded": True,
                "engine": "ngj.calculation_engine.ledger.RemedyLedger.compute_refund",
            }
        elif rid == "IN-CIV-DEPOSIT-TN-001":
            rule["version"] = 2
            rule["remedy"]["arithmetic"] = {
                "type": "deposit_setoff",
                "base": "security deposit",
                "deduction_heads": ["rent arrears", "repair cost beyond normal wear", "other contract-permitted sums"],
                "formula": "deposit - established permitted deductions",
                "floor": 0,
                "extent_whole_when": "deductions >= deposit (the defence covers the whole deposit, not 'part')",
                "excess_not_awarded": True,
                "engine": "ngj.calculation_engine.ledger.RemedyLedger.compute_refund",
            }
        elif rid == "IN-CIV-CONSUMER-001":
            rule["version"] = 2
            rule["remedy"]["arithmetic"] = {
                "type": "price_or_promised_refund",
                "base": "price or the refund/replacement term the respondent's own terms provide",
                "formula": "base - refunds/replacements already made; compensation is not computed",
                "floor": 0,
                "engine": "ngj.calculation_engine.ledger.RemedyLedger",
            }
        elif rid == "IN-CIV-DELAY-001":
            rule["remedy"]["arithmetic"] = {
                "type": "agreed_damages_cap",
                "cap": "sum named in the clause",
                "note": "s.74 reasonable compensation not exceeding the named sum is for the fact-finder; the engine only checks the arithmetic of the named sum and payments.",
            }
        else:
            rule["remedy"].setdefault("arithmetic", {"type": "unliquidated", "note": "quantum is for the fact-finder; the engine computes only verified sums and set-offs."})

        validate_conditions(rule)

    out = RULES / "civil-rules-v6.json"
    out.write_text(json.dumps(lib, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {out} ({out.stat().st_size} bytes), {len(lib['rules'])} rules")


if __name__ == "__main__":
    main()
