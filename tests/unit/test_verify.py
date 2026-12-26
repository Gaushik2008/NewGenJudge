"""Hybrid evidence verification: what the model may and may not change."""
from ngj.debate_engine.verify import GOOD, REVIEW, Reading, verify

LEASE = ("Lease dated 1 March 2026. The security deposit of Rs. 60,000 shall be returned to the Tenant within 30 days of vacating, "
         "less unpaid rent. The Landlord wrote on 4 July 2026: I have not received the keys.")
DOC = {1: {"text": LEASE, "stance": "admitted"}}


def reader(*answers):
    calls, it = [], iter(answers)

    def read(prompt, second):
        calls.append(second)
        return next(it)
    return read, calls


def good(passage="The security deposit of Rs. 60,000 shall be returned to the Tenant within 30 days of vacating, less unpaid rent."):
    return Reading(classification=GOOD, passage=passage)


def test_a_paraphrase_is_accepted_only_on_a_passage_that_is_in_the_document():
    claim = "The Tenant gets the deposit back inside a month of leaving, after any rent owing is taken off."
    read, calls = reader(good(), good())
    out = verify(claim, "", DOC, None, read)
    assert out["classification"] == GOOD and out["method"] == "hybrid" and out["passages"] and calls == [False, True]
    read, _ = reader(good(), Reading(classification="partially_supported"))    # the second reader finds something left out
    assert verify(claim, "", DOC, None, read)["classification"] == "partially_supported"
    read, _ = reader(good("The deposit comes back within a month."))           # a passage the model made up
    assert verify(claim, "", DOC, None, read)["classification"] == REVIEW


def test_a_model_never_overrides_an_exact_check_and_is_not_even_asked():
    read, calls = reader(good())
    out = verify("The security deposit was Rs. 90,000.", "", DOC, None, read)       # a figure the document does not have
    assert out["classification"] != GOOD and out["method"] == "rules: hard constraint" and calls == []
    out = verify("The lease says \"the deposit is forfeited on late payment\".", "", DOC, None, read)       # words not in the document
    assert out["classification"] != GOOD and calls == []
    out = verify("The deposit is Rs. 60,000.", "", {1: {"text": LEASE, "stance": "disputed"}}, None, read)  # disputed document
    assert out["classification"] == REVIEW and calls == []


def test_accepting_over_a_rule_objection_needs_a_second_independent_reading():
    claim = "The security deposit of Rs. 60,000 is to be returned within 30 days of vacating."     # drops "less unpaid rent"
    read, calls = reader(good(), Reading(classification="partially_supported"))
    out = verify(claim, "", DOC, None, read)
    assert out["rules_classification"] == "partially_supported" and calls == [False, True]
    assert out["classification"] == "partially_supported" and len(out["readings"]) == 2            # the acceptance does not stand
    read, _ = reader(good(), good())
    assert verify(claim, "", DOC, None, read)["classification"] == GOOD             # two readings agree, each on a real passage


def test_the_models_class_is_used_when_it_does_not_accept_and_no_answer_leaves_the_rules():
    read, _ = reader(Reading(classification="contradicted", passage="I have not received the keys."))
    assert verify("The Landlord confirmed that he got the keys back from the Tenant.", "", DOC, None, read)["classification"] == "contradicted"
    read, _ = reader(None)
    out = verify("The Landlord confirmed that he got the keys back from the Tenant.", "", DOC, None, read)
    assert out["method"] == "rules: no model reading" and out["classification"] == out["rules_classification"] != GOOD
