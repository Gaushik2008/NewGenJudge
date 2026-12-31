"""Rule library v6: versioned metadata, foundational corrections, corpus grounding and registry.

v6 is a candidate, not a validated default: the registry keeps the measured v5 active and v6 is
selected explicitly (or via NGJ_RULE_LIBRARY).  These tests lock the structure and the
corrections; they do not claim lawyer validation.
"""
import json
from pathlib import Path

import pytest

from ngj.symbolic import engine as E
from ngj.symbolic.issues import compile_issues

ROOT = Path(__file__).resolve().parents[2]
RULES_DIR = ROOT / "legal_data/rules"


@pytest.fixture(scope="module")
def v6():
    return E.load_rules(6)


@pytest.fixture(scope="module")
def v6_raw():
    return json.loads((RULES_DIR / "civil-rules-v6.json").read_text())


def test_registry_keeps_measured_v5_active_and_v6_candidate():
    reg = json.loads((RULES_DIR / "library.json").read_text())
    assert reg["active_version"] == 5 and reg["candidate_version"] == 6
    assert E.resolve_library_version() == 5
    assert E.load_rules()[0]["library_version"] == 5
    assert E.load_rules(6)[0]["library_version"] == 6


def test_v5_file_is_preserved_with_its_known_defect_wording():
    v5 = json.loads((RULES_DIR / "civil-rules-v5.json").read_text())
    assert v5["version"] == 5
    party = next(r for r in v5["rules"] if r["id"] == "IN-CIV-PARTY-001")
    p3 = next(p for p in party["any_of"] if p["id"] == "P3")
    assert "respondent's own words or conduct led" in p3["text"]  # the pre-v6 wording is untouched
    assert not (RULES_DIR / "civil-rules-v5.json").read_text().count("P5")


def test_v6_has_all_required_metadata_on_every_rule(v6):
    required = {"rule_id", "version", "jurisdiction", "statutory_basis", "effective_from", "elements",
                "burden_assignments", "defences", "exceptions", "dependencies", "relevant_precedents",
                "unresolved_legal_questions", "review_status", "provisions", "remedy", "procedural"}
    for r in v6:
        missing = required - set(r)
        assert not missing, (r["id"], missing)
        assert r["review_status"] == "not reviewed by a lawyer"
        assert r["statutory_basis"] and all(b["title"] for b in r["statutory_basis"])
        assert r["burden_assignments"]
        assert r["unresolved_legal_questions"]
    # the capacity rule itself carries the same metadata in the raw file
    raw = json.loads((RULES_DIR / "civil-rules-v6.json").read_text())
    cap = next(r for r in raw["rules"] if r["id"] == "IN-CIV-PARTY-001")
    assert {"statutory_basis", "unresolved_legal_questions", "review_status", "authority_decision_table"} <= set(cap)


def test_v6_provisions_all_exist_in_the_statute_packs(v6_raw):
    titles = {}
    for f in (ROOT / "legal_data/statutes").glob("*.json"):
        act = json.loads(f.read_text())
        for p in act.get("provisions", []):
            titles[(act.get("key"), str(p["number"]))] = p.get("title", "")
    for rule in v6_raw["rules"]:
        for p in rule["provisions"]:
            assert (p["act_key"], str(p["number"])) in titles, (rule["id"], p)


def test_v6_condition_text_never_asks_for_relief_or_a_legal_conclusion(v6):
    forbidden = ("relief", "is liable", "damages are", "compensation is")
    for r in v6:
        for x in E.conditions(r):
            low = x["text"].lower()
            assert not any(w in low for w in forbidden), (r["id"], x["id"])


def test_v6_authority_corrections_are_present(v6_raw):
    cap = next(r for r in v6_raw["rules"] if r["id"] == "IN-CIV-PARTY-001")
    p3 = next(p for p in cap["any_of"] if p["id"] == "P3")
    assert "OF THE RESPONDENT ITSELF" in p3["text"]
    assert "does not show his authority" in p3["text"]
    assert any(p["id"] == "P5" for p in cap["any_of"])
    n2 = next(n for n in cap["answers"] if n["id"] == "N2")
    assert "208" in n2["text"] and "known to that person" in n2["text"]
    assert (ROOT / cap["authority_decision_table"]).exists()


def test_v6_debt_gains_rejection_defence_and_sale_sections(v6):
    debt = next(r for r in v6 if r["id"] == "IN-CIV-DEBT-001")
    assert any(d["id"] == "D3" and "reject" in d["text"].lower() for d in debt["defences"])
    provs = {(p["act_key"], p["number"]) for p in debt["provisions"]}
    assert {("sale-of-goods-act-1930", n) for n in ("41", "42", "43", "55")} <= provs
    assert debt["remedy"]["arithmetic"]["type"] == "multi_line_claim"
    assert "purchase order" in debt["cause_of_action"]["keywords"]


def test_v6_deposit_rule_carries_setoff_arithmetic(v6):
    dep = next(r for r in v6 if r["id"] == "IN-CIV-DEPOSIT-TN-001")
    a = dep["remedy"]["arithmetic"]
    assert a["type"] == "deposit_setoff" and a["floor"] == 0 and a["excess_not_awarded"] is True


def test_v6_compiler_routes_the_two_template_failures():
    rules = E.load_rules(6)
    f03 = json.loads((ROOT / "benchmarks/judge_cases_v4/F03-both.json").read_text())
    text = " ".join([f03["case"]["title"], f03["case"]["summary"],
                     f03["submissions"]["A"]["statement"], f03["submissions"]["B"]["statement"]])
    assert compile_issues(text, "Gujarat", rules).primary_rule_id == "IN-CIV-DEBT-001"
    f16 = json.loads((ROOT / "benchmarks/judge_cases_v4/F16-b.json").read_text())
    text16 = " ".join([f16["case"]["title"], f16["case"]["summary"],
                       f16["submissions"]["A"]["statement"], f16["submissions"]["B"]["statement"]])
    assert compile_issues(text16, "Tamil Nadu", rules).primary_rule_id == "IN-CIV-DEPOSIT-TN-001"


def test_v6_is_marked_provisional_and_not_reviewed(v6_raw):
    assert "PROVISIONAL" in v6_raw["status"] and v6_raw["lifecycle"] == "candidate_unvalidated"
    assert "known_v5_defect" in v6_raw
