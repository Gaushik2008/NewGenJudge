"""Symbolic rule evaluation: the library is well formed, burdens are applied by rule, and nothing rests on words that are not in the record."""
import pytest
from sqlalchemy import select

from ngj.symbolic import engine as E

DEBT = next(r for r in E.load_rules() if r["id"] == "IN-CIV-DEBT-001")


def st(**over):
    base = {x["id"]: {"id": x["id"], "status": "not_established", "extent": "none", "contradicted": False, "source": "", "passage": "", "why": "", "note": ""}
            for x in DEBT["elements"] + DEBT["defences"]}
    for k, v in over.items():
        base[k] = {**base[k], **(v if isinstance(v, dict) else {"status": v, "extent": "whole" if v == "established" else "none"})}
    return base


def test_every_rule_is_complete_provisional_and_cites_only_provisions_in_the_corpus(session):
    from ngj.legal_engine.models import Act, Provision
    have = {(k, n) for k, n in session.execute(select(Act.key, Provision.number).join(Provision.act))}
    ids = [r["id"] for r in E.load_rules()]
    assert len(ids) == len(set(ids)) >= 5
    for r in E.load_rules():
        assert all((p["act_key"], p["number"]) in have for p in r["provisions"]), r["id"]
        assert r["verification_status"].startswith("provisional") and r["legal_review_status"] == "not reviewed by a lawyer"   # never presented as law
        assert not any("entitled" in x["text"].lower() or "relief" in x["text"].lower() for x in r["elements"] if r["id"] != "IN-CIV-CONTRACT-000"
                       and "entitles the claimant to have the sum" not in x["text"])      # no conclusion or relief as a condition


@pytest.mark.parametrize("statuses,expected", [
    ({"E1": "established", "E2": "established"}, "a_better_supported"),                                   # claim made out, payment only alleged
    ({"E1": "established", "E2": "established", "D1": "established"}, "b_better_supported"),                 # paid in full
    ({"E1": "established", "E2": "established", "D1": {"status": "established", "extent": "part"}}, "both_partially_supported"),   # part payment
    ({"E1": "established", "E2": "not_established"}, "insufficient_evidence"),                            # burden not discharged is not a finding for B
    ({"E1": "established", "E2": {"status": "not_established", "contradicted": True}}, "b_better_supported"),   # the condition is shown to be false
    ({"E1": "established", "E2": "established", "D2": "disputed"}, "insufficient_evidence"),                 # an answer resting on disputed material
    ({"E1": "established", "E2": "disputed"}, "insufficient_evidence"),
    ({"E1": "established", "E2": "established", "D3": "inapplicable"}, "a_better_supported"),
    ({"E1": "unknown", "E2": "established"}, "insufficient_evidence"),
])
def test_burdens_are_applied_by_rule_with_five_values(statuses, expected):
    assert E.evaluate(DEBT, st(**statuses))["state"] == expected


def test_a_status_must_rest_on_words_that_are_in_the_record():
    docs = {1: {"text": "Loan agreement. The Lender has lent Rs. 2,00,000 to the Borrower.", "stance": "admitted"},
            2: {"text": "Receipt. Received Rs. 2,00,000 in full repayment.", "stance": "disputed"}}
    said = {"A": "I lent the money and nothing came back.", "B": "I repaid everything. I accept the loan was given."}
    R = E.Reading
    got = E.check([R(id="E1", status="established", extent="whole", source="#1", passage="The Lender has lent Rs. 2,00,000 to the Borrower"),
                   R(id="E2", status="established", extent="whole", source="#1", passage="the due date has passed long ago"),       # not in the document
                   R(id="D1", status="established", extent="whole", source="#2", passage="Received Rs. 2,00,000 in full repayment"),   # disputed document
                   R(id="D2", status="established", extent="whole", source="statement B", passage="I repaid everything")], DEBT, docs, said)   # own statement
    assert got["E1"]["status"] == "established" and got["E2"]["status"] == "unknown" and got["D1"]["status"] == "disputed"
    assert got["D2"]["status"] == "not_established" and got["D3"]["status"] == "unknown" and got["D3"]["note"] == "not read"
    admission = E.check([R(id="E1", status="established", extent="whole", source="statement B", passage="I accept the loan was given")], DEBT, docs, said)
    assert admission["E1"]["status"] == "established"          # the other side's own words count against it
    said_only = E.check([R(id="D2", status="disputed", extent="none", source="statement B", passage="I repaid everything")], DEBT, docs, said)
    assert said_only["D2"]["status"] == "not_established"      # a defence that is only asserted is not "disputed evidence"
    located = E.check([R(id="E1", status="established", extent="whole", source="", passage="The Lender has lent Rs. 2,00,000 to the Borrower")], DEBT, docs, said)
    assert located["E1"]["status"] == "established" and located["E1"]["source"] == "#1"     # the words are found where they are, not where the model said


def test_the_issue_compiler_picks_a_template_from_the_dispute_or_says_it_could_not():
    assert E.compile_issue("Refund of a security deposit after vacating the flat")[0]["id"] == "IN-CIV-REFUND-001"
    assert E.compile_issue("Unpaid invoice for website work; the balance is outstanding")[0]["id"] == "IN-CIV-DEBT-001"
    rule, provisional = E.compile_issue("A disagreement between two neighbours about a shared wall")
    assert rule["id"] == "IN-CIV-CONTRACT-000" and provisional
