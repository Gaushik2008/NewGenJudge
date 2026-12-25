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


# ---- six support classes ---------------------------------------------------------------------------
LOAN = {1: {"stance": "admitted", "text": "Loan note dated 5 January 2026: Rs. 2,00,000 lent to the borrower. Three instalments have been received. "
                                          "Interest is not payable unless an instalment is more than 30 days late."}}
CALL = {1: {"stance": "admitted", "text": "Minutes of call, 14 February 2026: the parties discussed a possible extension of about two weeks. "
                                          "No extension was agreed. 480 of the 500 cartons were received."}}


def test_classes():
    def c(claim, docs):
        return support.assess(claim, "", docs)["classification"]

    assert c("Three instalments have been received.", LOAN) == "directly_supported"                     # restates the document
    assert c("The borrower has so far repaid three of the instalments on the note.", LOAN) == "requires_human_review"   # rewords it: not confirmed by rule
    assert c("No extension was agreed.", CALL) == "directly_supported"                                   # a true negative claim, restated
    assert c("No extension was agreed on the call of 14 February 2026.", CALL) == "requires_human_review"  # true, but it joins two sentences
    assert c("An extension was agreed on the call of 14 February 2026.", CALL) == "contradicted"         # the negative is in another sentence
    assert c("Interest is payable on the loan from the date of the note.", LOAN) == "contradicted"
    assert c("The loan note is dated 5 February 2026.", LOAN) == "contradicted"                          # the note gives another date
    assert c("520 cartons were received.", CALL) == "contradicted"                                       # counted things are checked like money
    assert c("The tenant repainted the kitchen before leaving.", LOAN) == "insufficient_evidence"
    assert c("Three instalments were received, so the borrower clearly intends to repay.", LOAN) == "insufficient_evidence"
    assert c("The parties agreed an extension.", {1: {"stance": "admitted", "text": "The parties discussed a possible extension."}}) == "ambiguous"
    assert c("Three instalments have been received.", {1: {**LOAN[1], "stance": "disputed"}}) == "requires_human_review"
    assert support.assess("Anything.", "", {})["classification"] == "insufficient_evidence"


def test_a_quotation_cut_before_if_or_only_after_is_selective():
    policy = {1: {"stance": "admitted", "text": "A refund is available within 10 days of delivery if the product is unused."}}
    email = {1: {"stance": "admitted", "text": "We will pay the balance only after the coupon feature is delivered."}}
    assert "selective_quotation" in support.assess('The policy says "a refund is available within 10 days of delivery".', "", policy)["kinds"]
    out = support.assess('The client wrote "We will pay the balance".', "", email)
    assert "selective_quotation" in out["kinds"] and out["classification"] == "partially_supported"
    assert out["checked"]["passage"].startswith("We will pay")


def test_a_claim_that_states_the_condition_is_not_flagged_for_omitting_it():
    lease = {1: {"stance": "admitted", "text": "Security deposit Rs. 60,000, refundable within 15 days of vacating, less unpaid rent and the cost of repairs."}}
    assert "condition_omitted" not in support.assess("Unpaid rent may be deducted from the refundable security deposit.", "", lease)["kinds"]
    assert "condition_omitted" in support.assess("The security deposit is refundable within 15 days of vacating.", "", lease)["kinds"]


def test_a_real_contract_clause_exemptions_figures_and_clause_scope():
    """Found on the demonstration case: each of these was wrongly rejected before."""
    contract = {1: {"stance": "admitted", "text": "Clause 7: For each day of delay the Supplier shall pay the Buyer Rs. 12,500 as agreed damages. "
                                                  "Clause 11: Neither party is liable for delay caused by strikes, provided it gives written notice within 7 days."}}
    notice = {1: {"stance": "admitted", "text": "The landlord is called upon to refund the security deposit of Rs. 1,50,000 within 15 days, failing which proceedings will be filed."}}

    def c(claim, docs):
        return support.assess(claim, "", docs)["classification"]
    assert c("The agreement excuses delay caused by strikes.", contract) == "partially_supported"          # true, but the notice condition is left out
    assert c("The agreement fixes Rs 12,500 a day for delay, so Rs 2,50,000 is due for 20 days.", contract) == "directly_supported"
    assert c("The supplier is liable for delay caused by strikes.", contract) == "contradicted"
    assert c("The agreed damages come to Rs 4,00,000 under the agreement for delay.", contract) != "directly_supported"
    assert "negation_mismatch" not in support.assess("The security deposit was Rs. 1,50,000.", "", notice)["kinds"]   # "failing which" is another clause


def test_only_a_restatement_is_accepted_by_rule():
    """Measured on unseen claims: rules that looked for faults accepted about a third of unsupported claims. So a claim is
    called directly supported only when it restates one passage; a rewording that passes every check is left for a reader."""
    cert = {1: {"stance": "admitted", "text": "Certificate of the Owner's architect dated 22 June 2026: The kitchen is complete. Tiling is complete in one of the "
                                              "two bathrooms. The Builder shall complete the work by 30 May 2026."}}
    chat = {1: {"stance": "admitted", "text": "Message from the Customer, 9 September 2026: I did not ask for a new battery. "
                                              "Message from the Garage, 9 September 2026: The battery was dead."}}

    def c(claim, docs):
        return support.assess(claim, "", docs)["classification"]
    assert c("The kitchen is complete.", cert) == "directly_supported"
    assert c("Tiling is complete.", cert) != "directly_supported"                       # true of one bathroom only
    assert c("Tiling is complete in both bathrooms.", cert) != "directly_supported"
    assert c("The Builder completed the work by 30 May 2026.", cert) == "insufficient_evidence"   # an obligation is not performance
    assert c("The Garage wrote that it did not ask for a new battery.", chat) == "contradicted"   # the Customer wrote that
    assert c("The Customer wrote that she did not ask for a new battery.", chat) != "contradicted"
    r = support.assess("The kitchen has been finished by the builder's team.", "", cert)
    assert r["classification"] == "requires_human_review" and r["flags"] == []                    # no fault found, not confirmed either
