"""Authority Verification Engine: decision-table integrity and the agency/notice/ratification rules."""
import json
from pathlib import Path

from ngj.authority.engine import (
    AuthorityFacts,
    assess_authority,
    decide_authority,
    load_decision_table,
)
from ngj.identity import resolve_identity

ROOT = Path(__file__).resolve().parents[2]
CAP = ROOT / "benchmarks/judge_cases_capacity"
V3 = ROOT / "benchmarks/judge_cases_v3"


def _case(path):
    case = json.loads(path.read_text())
    docs = {i + 1: {"text": f"{e['title']}. {e['text']}", "title": e["title"], "stance": e["stance"], "side": e["side"]}
            for i, e in enumerate(case["evidence"])}
    st = {s: case["submissions"][s]["statement"] for s in "AB"}
    ident = resolve_identity(docs, st, context=case["case"]["title"] + " " + case["case"]["summary"],
                             relief={s: case["submissions"][s].get("relief_sought", "") for s in "AB"})
    return docs, st, ident


def test_decision_table_is_well_formed_and_cites_only_sections_in_the_corpus():
    table = load_decision_table()
    assert table["version"] == 1 and len(table["rows"]) >= 12
    ids = [r["id"] for r in table["rows"]]
    assert len(ids) == len(set(ids))
    # every section the table cites exists in the ingested statute pack
    contract = json.loads((ROOT / "legal_data/statutes/contract-act-1872.json").read_text())
    have = {str(p["number"]) for p in contract["provisions"]}
    for row in table["rows"]:
        for s in row.get("sections", []):
            assert s in have, (row["id"], s)
    assert "self_source_rule" in table and "own receipt" in table["self_source_rule"]


def test_w13_post_notice_payment_does_not_bind_the_principal():
    docs, st, ident = _case(V3 / "W13-b.json")
    a = assess_authority(docs, st, ident)
    assert a.row_id == "AUTH-06"
    assert a.binds_principal is False and a.payment_to_agent_binds is False
    assert a.p3_status == "not_established" and a.n2_status == "established"
    assert "P3" in a.seeds and "N2" in a.seeds
    # the notice is dated before the receipt
    assert a.facts.notice_before_dealing is True and a.facts.notice_acknowledged is True


def test_c4_general_notice_acknowledged_by_the_buyer_has_the_same_effect():
    docs, st, ident = _case(CAP / "C4-unauthorised-b.json")
    a = assess_authority(docs, st, ident)
    assert a.row_id == "AUTH-06" and a.binds_principal is False


def test_c5_principals_own_letter_grants_actual_authority():
    docs, st, ident = _case(CAP / "C5-authorised-a.json")
    a = assess_authority(docs, st, ident)
    assert a.row_id == "AUTH-02" and a.binds_principal is True and a.p3_status == "established"
    assert a.facts.express_grant == "established"


def test_employee_cases_have_no_notice_and_no_principal_grant_in_the_record():
    for name in ("C1-employee-b.json", "C2-director-b.json"):
        docs, st, ident = _case(CAP / name)
        a = assess_authority(docs, st, ident)
        # identity resolves these as disclosed representatives (N1); authority itself does not invent a grant
        assert a.row_id in ("AUTH-08", "AUTH-00", "AUTH-12")
        assert a.facts.notice_to_third_party != "established"


# ---- pure decision table rows -------------------------------------------------
def test_own_capacity_and_personal_guarantee_rows():
    assert decide_authority(AuthorityFacts(respondent_is_actor=True, principal="")).row_id == "AUTH-00"
    assert decide_authority(AuthorityFacts(personal_undertaking=True)).row_id == "AUTH-01"


def test_ratification_cures_want_of_authority():
    a = decide_authority(AuthorityFacts(ratification="established"))
    assert a.row_id == "AUTH-05" and a.binds_principal is True


def test_termination_without_third_party_notice_is_not_dispositive():
    a = decide_authority(AuthorityFacts(terminated="established", notice_to_third_party="not_established"))
    assert a.row_id == "AUTH-07" and a.binds_principal is None


def test_only_a_self_source_leaves_authority_unestablished():
    f = AuthorityFacts(only_self_source=True,
                       self_source_ev=[{"source": "#2", "quote": "Signed: the agent himself"}])
    a = decide_authority(f)
    assert a.row_id == "AUTH-08" and a.p3_status == "unknown"


def test_no_authority_at_all_does_not_bind_the_principal():
    a = decide_authority(AuthorityFacts(terminated="established", notice_to_third_party="not_established",
                                       only_self_source=False, express_grant="not_established"))
    # termination without notice is AUTH-07 first; with no termination but no grant -> AUTH-09
    assert a.row_id == "AUTH-07"
    a2 = decide_authority(AuthorityFacts(express_grant="not_established"))
    assert a2.row_id == "AUTH-09" and a2.binds_principal is False


def test_disputed_authority_material_goes_to_human_review():
    a = decide_authority(AuthorityFacts(disputed_material=True, express_grant="unknown",
                                         notice_to_third_party="unknown"))
    assert a.row_id == "AUTH-10" and a.p3_status == "disputed"


def test_notice_after_the_dealing_does_not_trigger_the_notice_row():
    f = AuthorityFacts(notice_to_third_party="established", notice_before_dealing=False,
                       notice_ev=[{"source": "#1", "quote": "notice", "date": "20 March 2026"}],
                       dealing_date="1 March 2026")
    a = decide_authority(f)
    assert a.row_id != "AUTH-06"


def test_a_representatives_own_receipt_is_recorded_as_a_self_source_not_a_grant():
    docs = {1: {"text": "RECEIPT. Received Rs 50,000. Signed: Biju."}}
    a = assess_authority(docs, {"A": "I paid Biju", "B": "Biju was our agent"})
    assert a.facts.only_self_source is True
    assert a.facts.express_grant != "established"
