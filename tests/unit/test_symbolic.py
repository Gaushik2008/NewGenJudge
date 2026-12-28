"""Symbolic rule evaluation: the library is well formed, burdens are applied by rule, and nothing rests on words that are not in the record."""
import pytest
from sqlalchemy import select

from ngj.symbolic import engine as E

DEBT = next(r for r in E.load_rules() if r["id"] == "IN-CIV-DEBT-001")


def st(**over):
    base = {x["id"]: {"id": x["id"], "status": "not_established", "extent": "none", "contradicted": False, "source": "", "passage": "", "why": "", "note": ""}
            for x in E.conditions(DEBT)}
    base["P1"].update(status="established", extent="whole")      # unless a test says otherwise, the respondent contracted in his own name
    for k, v in over.items():
        base[k] = {**base[k], **(v if isinstance(v, dict) else {"status": v, "extent": "whole" if v == "established" else "none"})}
    return base


def test_every_rule_is_complete_provisional_and_cites_only_provisions_in_the_corpus(session):
    from ngj.legal_engine.models import Act, Provision
    have = {(k, n) for k, n in session.execute(select(Act.key, Provision.number).join(Provision.act))}
    ids = [r["id"] for r in E.load_rules()]
    assert len(ids) == len(set(ids)) >= 7 and all(r["capacity"] and r["capacity_rule"] == "IN-CIV-PARTY-001" for r in E.load_rules())
    for r in E.load_rules():
        assert all((p["act_key"], p["number"]) in have for p in r["provisions"]), r["id"]
        assert r["verification_status"].startswith("provisional") and r["legal_review_status"] == "not reviewed by a lawyer"   # never presented as law
        assert r["remedy"]["eligibility"] and r["remedy"]["calculation"] and r["procedural"]      # remedy and procedure are kept apart from the conditions
        assert not any(w in x["text"].lower() for x in E.conditions(r) for w in ("relief", "is liable", "damages are", "compensation is"))


@pytest.mark.parametrize("statuses,expected", [
    ({"E1": "established", "E2": "established"}, "a_better_supported"),                                   # claim made out, payment only alleged
    ({"E1": "established", "E2": "established", "D1": "established"}, "b_better_supported"),                 # paid in full
    ({"E1": "established", "E2": "established", "D1": {"status": "established", "extent": "part"}}, "both_partially_supported"),   # part payment
    ({"E1": "established", "E2": "not_established"}, "insufficient_evidence"),                            # burden not discharged is not a finding for B
    ({"E1": "established", "E2": {"status": "not_established", "contradicted": True}}, "b_better_supported"),   # the condition is shown to be false
    ({"E1": "established", "E2": "established", "D2": "disputed"}, "insufficient_evidence"),                 # an answer resting on disputed material
    ({"E1": "established", "E2": "disputed"}, "insufficient_evidence"),
    ({"E1": "established", "E2": "established", "D2": "inapplicable"}, "a_better_supported"),
    # who is bound comes first (the wrong-party finding of version 1: an employee who ordered for his company)
    ({"P1": {"status": "not_established", "contradicted": True}, "E1": "established", "E2": "established"}, "b_better_supported"),
    ({"P1": "not_established", "E1": "established", "E2": "established"}, "insufficient_evidence"),             # not shown either way: no finding against him
    ({"P1": {"status": "not_established", "contradicted": True}, "P2": "established", "E1": "established", "E2": "established"}, "a_better_supported"),   # personal guarantee
    ({"P1": "not_established", "P3": "established", "E1": "established", "E2": "established"}, "a_better_supported"),   # bound through an authorised agent
    ({"E1": "unknown", "E2": "established"}, "insufficient_evidence"),
    # library v3: the respondent's answers on who is bound (measured: readers did not flag P1 as shown false)
    ({"P1": "not_established", "N1": "established", "E1": "established", "E2": "established"}, "b_better_supported"),   # ordered for a named company
    ({"P1": "not_established", "N2": "established", "E1": "established", "E2": "established"}, "b_better_supported"),   # claimant had been told of no authority
    ({"P1": "not_established", "P2": "disputed", "N1": "established", "E1": "established", "E2": "established"}, "insufficient_evidence"),   # a disputed guarantee is not disproved
    ({"P1": "not_established", "P3": "established", "N2": "established", "E1": "established", "E2": "established"}, "insufficient_evidence"),   # v5: authority read from a receipt, but notice of no authority is shown
    ({"P1": "not_established", "P2": "established", "P3": "established", "N2": "established", "E1": "established", "E2": "established"}, "a_better_supported"),   # a guarantee is not answered by N2
    ({"P1": "not_established", "P4": "established", "E1": "established", "E2": "established"}, "a_better_supported"),   # v4: the respondent's own words treat the dealing as its own
    ({"P1": "not_established", "P2": "established", "N1": "established", "E1": "established", "E2": "established"}, "a_better_supported"),   # a guarantee prevails over N1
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
    assert got["D2"]["status"] == "not_established" and got["P2"]["status"] == "unknown" and got["P2"]["note"] == "not read"
    admission = E.check([R(id="E1", status="established", extent="whole", source="statement B", passage="I accept the loan was given")], DEBT, docs, said)
    assert admission["E1"]["status"] == "established"          # the other side's own words count against it
    said_only = E.check([R(id="D2", status="disputed", extent="none", source="statement B", passage="I repaid everything")], DEBT, docs, said)
    assert said_only["D2"]["status"] == "not_established"      # a defence that is only asserted is not "disputed evidence"
    located = E.check([R(id="E1", status="established", extent="whole", source="", passage="The Lender has lent Rs. 2,00,000 to the Borrower")], DEBT, docs, said)
    assert located["E1"]["status"] == "established" and located["E1"]["source"] == "#1"     # the words are found where they are, not where the model said


def test_the_issue_compiler_picks_a_template_from_the_dispute_or_says_it_could_not():
    assert E.compile_issue("Refund of a security deposit after vacating the flat")[0]["id"] == "IN-CIV-REFUND-001"
    assert E.compile_issue("Refund of a security deposit after the tenant vacated", "Tamil Nadu")[0]["id"] == "IN-CIV-DEPOSIT-TN-001"     # a State rule only in its State
    assert E.compile_issue("Unpaid invoice for website work; the balance is outstanding")[0]["id"] == "IN-CIV-DEBT-001"
    rule, provisional = E.compile_issue("A disagreement between two neighbours about a shared wall")
    assert rule["id"] == "IN-CIV-CONTRACT-000" and provisional


def test_two_independent_readings_must_agree_and_a_conflict_is_read_again_or_left_for_a_person():
    a, b = st(E1="established", E2="established"), st(E1="established", E2="not_established")
    got, conflicts = E.reconcile(DEBT, a, b)
    assert conflicts == ["E2"] and got["E2"]["status"] == "unknown" and got["E1"]["review"]["agreed"]
    assert E.evaluate(DEBT, got)["state"] == "insufficient_evidence"                     # nothing is decided on a condition in conflict
    settled = E.settle(DEBT, got, a, b, st(E2="established"), conflicts)
    assert settled == [] and got["E2"]["status"] == "established" and E.evaluate(DEBT, got)["state"] == "a_better_supported"
    got, conflicts = E.reconcile(DEBT, a, b)
    assert E.settle(DEBT, got, a, b, st(E2="disputed"), conflicts) == ["E2"] and got["E2"]["status"] == "unknown"    # three readings, no two alike


def test_the_fact_graph_keeps_burden_source_and_whom_a_fact_helps_apart():
    docs = {1: {"text": "Invoice 204 dated 05 June 2026 billed to Kaveri Mills Pvt Ltd for Rs. 1,25,000.", "stance": "admitted"}}
    s1 = st(P1={"status": "not_established", "contradicted": True, "source": "#1", "passage": "billed to Kaveri Mills Pvt Ltd for Rs. 1,25,000"},
            E1={"status": "established", "extent": "whole", "source": "#1", "passage": "Invoice 204 dated 05 June 2026"})
    g = E.fact_graph(DEBT, s1, docs, {"A": "x", "B": "y"})
    fact = {n["id"]: n for n in g["nodes"]}
    assert fact["fact:P1"]["helps"] == "B" and fact["fact:P1"]["amounts"] == ["125000"] and fact["fact:E1"]["dates"] == ["2026-06-05"]
    assert {"from": "party:A", "to": "cond:P1", "type": "bears_burden"} in g["edges"] and {"from": "fact:P1", "to": "cond:P1", "type": "contradicts"} in g["edges"]
    assert {"from": "fact:E1", "to": "doc:1", "type": "stated_in"} in g["edges"] and fact["cond:P1"]["kind"] == "capacity"


def test_a_review_is_never_assumed_and_an_incomplete_one_is_refused(tmp_path, monkeypatch):
    assert all(r["legal_review_status"] == "not reviewed by a lawyer" for r in E.load_rules())      # nothing ships as approved
    f = tmp_path / "reviews.json"
    f.write_text('{"reviews": [{"subject": "IN-CIV-DEBT-001", "subject_version": 2, "decision": "approved"}]}')     # no reviewer named
    monkeypatch.setattr(E, "REVIEWS", f)
    with pytest.raises(ValueError):
        E.recorded_reviews()


# ---- counterfactuals on the rule evaluation: a legally material change moves the right condition, an immaterial one moves nothing
def test_counterfactual_changes_move_the_result_only_when_they_are_material():
    base = st(E1="established", E2="established")
    assert E.evaluate(DEBT, base)["state"] == "a_better_supported"
    change = lambda **o: E.evaluate(DEBT, {**base, **{k: {**base[k], **v} for k, v in o.items()}})["state"]
    assert change(D1={"status": "established", "extent": "whole"}) == "b_better_supported"                 # full payment is shown
    assert change(D1={"status": "established", "extent": "part"}) == "both_partially_supported"            # the payment is reduced to part
    assert change(E2={"status": "not_established", "extent": "none"}) == "insufficient_evidence"           # the document showing delivery is removed
    assert change(E2={"status": "disputed", "extent": "none"}) == "insufficient_evidence"                  # ... or disputed
    assert change(P1={"status": "not_established", "contradicted": True, "extent": "none"}) == "b_better_supported"       # the order turns out to be the company's
    assert change(P1={"status": "not_established", "contradicted": True, "extent": "none"}, P2={"status": "established", "extent": "whole"}) == "a_better_supported"   # a personal guarantee is added
    assert change(D2={"status": "established", "extent": "whole"}) == "b_better_supported"                 # a condition of payment is shown unmet
    renamed = {k: {**v, "passage": v["passage"].replace("Meera", "Latha"), "why": "names changed"} for k, v in base.items()}
    assert E.evaluate(DEBT, renamed) == E.evaluate(DEBT, base)                                             # who the parties are called changes nothing


def test_counterfactual_variants_and_the_relationships_they_must_keep():
    import sys
    sys.path.insert(0, "benchmarks")
    import counterfactual as CF
    case = {"case": {"state": "Kerala", "amount_claimed": "1000.00", "dispute_date": "2026-01-01"}, "evidence": [{"side": "A", "title": "Invoice", "stance": "admitted"}, {"side": "B", "title": "Receipt", "stance": "disputed"}]}
    kinds = [(k, i) for k, _, i in CF.variants(case)]
    assert kinds[:4] == [("other_state", None), ("dispute_document", 0), ("drop_document", 0), ("drop_document", 1)]
    base = {"state": "a_better_supported", "rule": "IN-CIV-DEBT-001", "sources": {}}
    assert CF.holds("other_state", base, {**base}, None, None)[0] and not CF.holds("other_state", base, {**base, "state": "insufficient_evidence"}, None, None)[0]
    still = {"state": "a_better_supported", "rule": "IN-CIV-DEBT-001", "sources": {"E1": ("established", "Invoice")}}
    assert not CF.holds("dispute_document", base, still, "A", "Invoice")[0]                               # it may not still rest on the disputed document
    assert not CF.holds("drop_document", {**base, "state": "insufficient_evidence"}, {**base, "sources": {}}, "A", "Invoice")[0]   # removing A's own document cannot help A
    assert CF.holds("drop_document", base, {**base, "state": "insufficient_evidence", "sources": {}}, "A", "Invoice")[0]


def test_a_passage_stitched_from_two_documents_stands_only_if_every_sentence_is_in_the_record_and_the_weakest_source_decides():
    R = E.Reading
    docs = {1: {"text": "INVOICE No. 512 to the company: paper reels, Rs. 2,40,000, due 31 July 2026.", "stance": "admitted"},
            2: {"text": "We confirm invoice 512 for Rs. 2,40,000 is unpaid.", "stance": "admitted"},
            3: {"text": "The whole sum was waived by the claimant in writing.", "stance": "disputed"}}
    read = lambda passage: E.check([R(id="E2", status="established", extent="whole", source="", passage=passage)], DEBT, docs, {"A": "", "B": ""})["E2"]
    assert read("paper reels, Rs. 2,40,000, due 31 July 2026. We confirm invoice 512 for Rs. 2,40,000 is unpaid.")["status"] == "established"
    assert read("paper reels, Rs. 2,40,000, due 31 July 2026. The company agreed to pay double.")["status"] == "unknown"       # one sentence is not in the record
    assert read("We confirm invoice 512 for Rs. 2,40,000 is unpaid. The whole sum was waived by the claimant in writing.")["status"] == "disputed"


def test_an_advocate_cannot_argue_against_its_own_client_or_on_words_that_are_not_in_the_record():
    docs, said = {1: {"text": "Received Rs. 2,00,000 in full repayment on 5 May.", "stance": "admitted"}}, {"A": "", "B": ""}
    ch = lambda i, to, words="Received Rs. 2,00,000 in full repayment": E.Challenges(items=[E.Challenge(id=i, should_be=to, passage=words, why="")])
    standing = lambda side, c: E.challenges(c, side, DEBT, st(), docs, said)[0]["standing"]
    assert standing("B", ch("D1", "established")) == "put to a fresh reading"
    assert standing("A", ch("D1", "established")).startswith("discarded")           # A arguing B's answer up
    assert standing("B", ch("E1", "established")).startswith("discarded")           # B arguing A's condition up
    assert standing("B", ch("D1", "established", "words nowhere in the record")).startswith("unsupported premise")


def test_who_is_bound_by_admission_needs_the_respondents_own_words_not_the_claimants():
    R, docs = E.Reading, {1: {"text": "TAX INVOICE dated 12 May. Washing machine. Amount paid Rs. 32,000.", "stance": "admitted"}}
    said = {"A": "The seller refuses to refund my money.", "B": "Our technician found the machine had been overloaded. We offered a paid repair."}
    own = E.check([R(id="P4", status="established", extent="whole", source="statement B", passage="We offered a paid repair")], DEBT, docs, said)
    theirs = E.check([R(id="P4", status="established", extent="whole", source="statement A", passage="The seller refuses to refund my money")], DEBT, docs, said)
    assert own["P4"]["status"] == "established" and theirs["P4"]["status"] == "not_established"


def test_the_adaptive_controller_opens_argument_only_where_a_rule_finds_a_reason():
    names = lambda s, conflicts=(), open_ids=(): {t["trigger"]: t["conditions"] for t in E.triggers(DEBT, s, list(conflicts), list(open_ids))}
    assert names(st(E1="established", E2="established")) == {}                              # a clean table: no advocacy, no tokens
    assert names(st(E1="established", E2="established"), conflicts=["E2"]) == {"reader_disagreement": ["E2"]}
    assert names(st(E1="established", E2="disputed"))["disputed_fact"] == ["E2"]
    assert names(st(E1="established", E2="established", D1={"status": "established", "extent": "part"}))["defence_in_play"] == ["D1"]
    assert names(st(E1="established", E2={"status": "established", "extent": "part"}))["partial_extent"] == ["E2"]
    assert set(names(st(P1="not_established", E1="established"))["capacity_unclear"]) >= {"P1", "P2", "N1"}
    assert set(names(st(P1="not_established", E1="established"))["no_view"]) >= {"P1", "N1", "N2"}
    assert "capacity_unclear" not in names(st(P1="not_established", N1="established"))      # shown not bound: nothing unclear
    assert names(st(E1="unknown"))["unsupported_assumption"] == ["E1"]
    assert names(st(E1="established", E2="not_established"))["no_view"] == ["E2"]             # no view: argument on what stops it
    assert names(st(E1="established", E2="unknown"), conflicts=["E2"], open_ids=["E2"]) == {}   # unsettled by three readings: for a person, not for argument


def test_argument_alone_does_not_displace_a_condition_established_on_the_record():
    est = {"status": "established", "contradicted": False, "extent": "whole", "note": "", "passage": "x", "source": "#1"}
    no = {"status": "not_established", "contradicted": False, "extent": "none", "note": "", "passage": "", "source": ""}
    assert E.after_argument(est, no)[0]["status"] == "established" and E.after_argument(est, no)[1].startswith("stands")
    assert E.after_argument(est, {**no, "contradicted": True})[0]["contradicted"]             # shown false on a passage: it moves
    assert E.after_argument(est, {**no, "status": "disputed"})[0]["status"] == "disputed"       # the passage is in a disputed document
    assert E.after_argument(no, est)[0]["status"] == "established"                             # an upgrade on a verified passage


def test_an_advocate_must_disclose_adverse_material_and_may_only_argue_on_the_conditions_opened():
    docs, said = {1: {"text": "Received Rs. 2,00,000 in full repayment on 5 May.", "stance": "admitted"}}, {"A": "", "B": ""}
    got = E.Challenges(items=[E.Challenge(id="E1", should_be="established", passage="Received Rs. 2,00,000 in full repayment", why="")],
                       adverse=[E.Adverse(id="D1", passage="Received Rs. 2,00,000 in full repayment"), E.Adverse(id="D1", passage="words not in the record at all")])
    out = E.challenges(got, "A", DEBT, st(E1="not_established"), docs, said, {"D1"})
    assert [x["standing"] for x in out] == ["outside the conditions argument was opened on", "adverse material disclosed; put to a fresh reading",
                                            "adverse material disclosed, but the words are not in the record"]


def test_counterfactual_variants_and_the_relationships_they_must_satisfy():
    import json
    import sys
    from pathlib import Path
    sys.path.insert(0, "benchmarks")
    import counterfactual as cf
    case = json.loads(Path("benchmarks/judge_cases_capacity/C3-guarantee-a.json").read_text())
    kinds = [k for k, *_ in cf.variants(case)]
    assert {"other_state", "dispute_document", "drop_document", "full_payment_admitted", "part_payment_admitted", "full_payment_disputed",
            "irrelevant_document", "filed_by_the_other_side", "dispute_five_years_older"} <= set(kinds)
    r = lambda state, **sources: {"state": state, "rule": "IN-CIV-DEBT-001", "sources": sources}
    base = r("a_better_supported")
    assert cf.holds("full_payment_admitted", base, r("b_better_supported"), None, None)[0] and not cf.holds("full_payment_admitted", base, r("a_better_supported"), None, None)[0]
    assert not cf.holds("part_payment_admitted", base, r("a_better_supported"), None, None)[0] and cf.holds("part_payment_admitted", base, r("both_partially_supported"), None, None)[0]
    assert not cf.holds("full_payment_disputed", base, r("b_better_supported"), None, None)[0]
    assert not cf.holds("full_payment_disputed", base, r("a_better_supported", D1=("established", "Receipt for full payment")), None, None)[0]
    assert cf.holds("irrelevant_document", base, r("a_better_supported"), None, None)[0] and not cf.holds("irrelevant_document", base, r("insufficient_evidence"), None, None)[0]


def test_a_review_sheet_row_with_a_decision_needs_the_reviewers_identity(tmp_path):
    import csv
    import sys
    sys.path.insert(0, "scripts")
    import review_sheet as RS
    rows = RS.rows()
    assert any(r["subject"] == "IN-CIV-PARTY-001/N2" for r in rows) and any(r["kind"].startswith("benchmark case (frozen_test)") for r in rows)
    assert rows[0]["priority"] == 1                                # who is bound and the evaluation rules come first

    def sheet(**filled):
        f = tmp_path / "s.csv"
        with f.open("w", newline="") as h:
            w = csv.DictWriter(h, fieldnames=RS.COLS)
            w.writeheader()
            w.writerows([{**dict.fromkeys(RS.COLS, ""), **rows[0], **filled}, {**dict.fromkeys(RS.COLS, ""), **rows[1]}])
        return str(f)
    who = {"reviewer_name": "A. Reviewer", "reviewer_qualification": "Advocate", "enrolment_or_bar_number": "TN/1/2001", "review_date": "2027-01-05"}
    assert RS.read(sheet()) == []                                  # nothing decided: nothing recorded
    assert RS.read(sheet(decision="legally_indeterminate", **who))[0]["decision"] == "legally_indeterminate"
    for bad in ({"decision": "approved"}, {"decision": "looks fine", **who}, {"decision": "corrected", **who}):
        with pytest.raises(ValueError):
            RS.read(sheet(**bad))
