"""End-to-end deterministic layer regression for the four stage-1 priority failures.

The model readings are scripted to reproduce the recorded failure modes (a receipt treated as
authority, a shop name that blocks capacity, a mis-attributed quotation, and a set-off misread
as part).  The product code never references these case ids or expected outcomes; the cases are
fixtures.  No hosted model is called.
"""
import json
from pathlib import Path

from ngj.symbolic import engine as E
from ngj.symbolic.deterministic import deterministic_review
from ngj.symbolic.issues import compile_issues

ROOT = Path(__file__).resolve().parents[2]
RULES6 = E.load_rules(6)


def _case(rel: str):
    return json.loads((ROOT / rel).read_text())


def _docs(case):
    return {i + 1: {"text": f"{e['title']}. {e['text']}", "title": e["title"], "stance": e["stance"],
                    "side": e["side"], "kind": e["kind"]} for i, e in enumerate(case["evidence"])}


def _statements(case):
    return {s: case["submissions"][s]["statement"] for s in "AB"}


def _rule(case):
    text = " ".join([case["case"]["title"], case["case"]["summary"], *(_statements(case).values())])
    return compile_issues(text, case["case"].get("state"), RULES6).primary


def _table(rule):
    return {x["id"]: {"id": x["id"], "status": "not_established", "extent": "none", "contradicted": False,
                      "source": "", "passage": "", "why": "", "note": ""} for x in E.conditions(rule)}


def _review(case, st, amount=None):
    rule = _rule(case)
    return rule, deterministic_review(
        rule, st, _docs(case), _statements(case),
        context=case["case"]["title"] + " " + case["case"]["summary"],
        relief={s: case["submissions"][s].get("relief_sought", "") for s in "AB"},
        case_amount=amount or case["case"].get("amount_claimed"))


def test_w13_representatives_own_receipt_does_not_establish_authority():
    case = _case("benchmarks/judge_cases_v3/W13-b.json")
    rule = _rule(case)
    st = _table(rule)
    receipt, notice = case["evidence"][1]["text"], case["evidence"][0]["text"]
    st["P3"].update(status="established", extent="whole", source="#2",
                    passage=receipt[receipt.find("RECEIPT"):receipt.find("The receipt carries")])
    st["N2"].update(status="established", extent="whole", source="#1",
                    passage=notice[notice.find("Please note"):notice.find("Signed")])
    st["E1"].update(status="established", extent="whole", source="#2",
                    passage="Received from Sharma Tile House, Ajmer, Rs 1,10,000 in cash")
    st["E2"].update(status="established", extent="whole", source="#3", passage="No tiles came")
    before_p3 = st["P3"]["status"]

    rule, rev = _review(case, st, "110000")

    assert rev.evaluation["state"] == "b_better_supported"
    assert rev.table["P3"]["status"] == "not_established" and rev.table["P3"]["contradicted"] is True
    assert rev.table["E1"]["contradicted"] is True  # payment to a non-binding recipient
    assert any(c.condition == "P3" and c.kind == "authority" for c in rev.corrections)
    # the input table is not mutated
    assert st["P3"]["status"] == before_p3 == "established"


def test_f14_capacity_not_in_dispute_is_not_blocked_by_a_trading_name():
    case = _case("benchmarks/judge_cases_v4/F14-a.json")
    rule = _rule(case)
    st = _table(rule)
    for cid in [c["id"] for c in rule["elements"]]:
        st[cid].update(status="established", extent="whole", source="#1",
                       passage="Shop warranty: if a manufacturing defect appears within 30 days")
    # every P/N left unresolved, reproducing the stage-1 block
    rule, rev = _review(case, st, "28999")
    assert rev.evaluation["state"] == "a_better_supported", rev.evaluation
    assert {"P4", "P5"} & set(rev.seeds_applied)
    assert rev.table["P5"]["status"] == "established"


def test_f16_setoff_exceeding_the_deposit_is_whole_not_part():
    case = _case("benchmarks/judge_cases_v4/F16-b.json")
    rule = _rule(case)
    assert rule["id"] == "IN-CIV-DEPOSIT-TN-001"
    st = _table(rule)
    st["P1"].update(status="established", extent="whole", source="#1",
                    passage="between Mr K. Subramaniam (Owner) and Mr Arun Prasad (Tenant)")
    for cid in ("E1", "E2"):
        st[cid].update(status="established", extent="whole", source="#1",
                       passage="Deposit Rs 60,000, refundable on vacating after adjusting rent arrears")
    note = case["evidence"][1]["text"]
    st["D1"].update(status="established", extent="part", source="#2",
                    passage=note[note.find("Agreed:"):note.find("Signed")])
    rule, rev = _review(case, st, "60000")
    assert rev.evaluation["state"] == "b_better_supported"
    assert rev.table["D1"]["extent"] == "whole"
    assert rev.remedy and rev.remedy["refund_due"] == "0.00"
    assert any(c.field == "extent" and c.after == "whole" for c in rev.corrections)


def test_f03_misattributed_rejection_is_recovered_and_the_result_is_partial():
    case = _case("benchmarks/judge_cases_v4/F03-both.json")
    rule = _rule(case)
    assert rule["id"] == "IN-CIV-DEBT-001"
    st = _table(rule)
    st["P1"].update(status="established", extent="whole", source="#1",
                    passage="PURCHASE ORDER dated 1 February 2026 from Meera Garments to Narmada Textile Mill")
    st["E1"].update(status="established", extent="whole", source="#1",
                    passage="two lots at Rs 160 per metre, total Rs 3,60,000")
    st["E2"].update(status="established", extent="whole", source="#2",
                    passage="Lot 1: 1,250 metres received on 12 February 2026. Lot 2: 1,000 metres received on 24 February 2026.")
    reject = case["evidence"][2]["text"]
    st["D3"].update(status="established", extent="part", source="#1",
                    passage=reject[reject.find("We reject"):reject.find("Please collect")])
    rule, rev = _review(case, st, "360000")
    assert rev.evaluation["state"] == "both_partially_supported", rev.evaluation
    d3_ref = rev.references["D3"]
    assert d3_ref["status"] == "recovered_wrong_document" and d3_ref["match"]["ordinal"] == "D3"
    assert any(e["condition"] == "D3" and e["recovered"] for e in rev.reference_log)


def test_a_clean_table_is_not_downgraded_by_the_layer():
    rule = next(r for r in RULES6 if r["id"] == "IN-CIV-DEBT-001")
    st = _table(rule)
    st["P1"].update(status="established", extent="whole", source="#1", passage="Invoice to Riya for design work Rs 30,000")
    st["E1"].update(status="established", extent="whole", source="#1", passage="Agreement for design work, fee Rs 30,000")
    st["E2"].update(status="established", extent="whole", source="#1", passage="Invoice dated 1 March, balance Rs 30,000 due")
    docs = {1: {"text": "INVOICE dated 1 March 2026 to Riya. Design fee Rs 30,000 due.", "stance": "admitted"}}
    rev = deterministic_review(rule, st, docs, {"A": "I did the work", "B": ""}, case_amount="30000")
    assert rev.evaluation["state"] == "a_better_supported"
    assert not [c for c in rev.corrections if c.field in ("extent", "authority_sensitive_element")]
