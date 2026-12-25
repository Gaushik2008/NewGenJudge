from ngj.debate_engine import support

CONTRACT = {1: {"stance": "admitted", "text": "Supply agreement. Clause 11: Neither party is liable for delay caused by strikes, "
                "provided it gives written notice within 7 days. Clause 7: for each day of delay the Supplier shall pay Rs. 12,500."}}


def kinds(claim, cited=CONTRACT, opposing=None, reasoning=""):
    return support.assess(claim, reasoning, cited, opposing)


def test_claim_that_tracks_the_document_is_supported():
    r = kinds("Clause 7 makes the Supplier pay Rs. 12,500 for each day of delay.")
    assert r["level"] == "lexical_support" and r["flags"] == []


def test_existing_document_that_does_not_address_the_claim():
    r = kinds("The washing machine drum stopped spinning within the warranty period.")
    assert r["level"] == "not_shown" and "citation_does_not_address_claim" in r["kinds"]


def test_misquotation_is_caught():
    r = kinds('The agreement says "the Supplier is never liable for any delay whatsoever".')
    assert "misquotation" in r["kinds"]


def test_selective_quotation_is_caught():
    r = kinds('Clause 11 says "Neither party is liable for delay caused by strikes" so the Supplier owes nothing for delay.')
    assert "selective_quotation" in r["kinds"] and "misquotation" not in r["kinds"]
    full = kinds('Clause 11 says "Neither party is liable for delay caused by strikes, provided it gives written notice within 7 days".')
    assert "selective_quotation" not in full["kinds"]


def test_figure_not_in_the_cited_document():
    r = kinds("The agreement fixes delay damages of Rs. 25,000 a day against the Supplier.")
    assert "unsupported_figure" in r["kinds"] and "Rs 25000" in " ".join(r["flags"])
    assert "unsupported_figure" not in kinds("The agreement fixes delay damages of Rs 12,500 a day against the Supplier.")["kinds"]


def test_reliance_on_disputed_and_contradicted_evidence():
    disputed = {2: {"stance": "disputed", "text": "Receipt: repainting of the flat, Rs. 15,000 paid to the painter."}}
    assert "disputed_evidence" in kinds("The painter was paid Rs. 15,000 for repainting the flat.", disputed)["kinds"]
    other = {3: {"stance": "admitted", "text": "Bank statement: Rs. 9,000 paid to the painter for repainting."}}
    r = kinds("The painter was paid Rs. 15,000 for repainting the flat.", disputed, other)
    assert "contradictory_evidence" in r["kinds"]


def test_no_evidence_cited_is_its_own_level():
    assert support.assess("Anything at all.", "", {})["level"] == "no_evidence_cited"


def test_judgment_page_relevance():
    page = "Section 74 of the Contract Act applies to forfeiture of earnest money as a penalty; reasonable compensation."
    assert support.page_addresses_point("Forfeiture of the deposit is a penalty needing reasonable compensation under section 74.", page)
    assert not support.page_addresses_point("The tenant vacated the flat and the landlord kept the painting charges.", page)
