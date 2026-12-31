"""Party Identity Resolver: trading names, admissions, representatives, guarantees and ambiguity.

These tests drive the resolver over the real benchmark case packets.  The product code contains
no case ids and no expected outcomes; the cases are used here as labelled fixtures.
"""
import json
from pathlib import Path

import pytest

from ngj.identity import resolve_identity

ROOT = Path(__file__).resolve().parents[2]
CAP = ROOT / "benchmarks/judge_cases_capacity"
V3 = ROOT / "benchmarks/judge_cases_v3"
V4 = ROOT / "benchmarks/judge_cases_v4"


def resolve_case(path: Path):
    case = json.loads(path.read_text())
    docs = {i + 1: {"text": f"{e['title']}. {e['text']}", "title": e["title"], "stance": e["stance"],
                    "side": e["side"], "kind": e["kind"]} for i, e in enumerate(case["evidence"])}
    statements = {s: case["submissions"][s]["statement"] for s in "AB"}
    relief = {s: case["submissions"][s].get("relief_sought", "") for s in "AB"}
    ctx = case["case"]["title"] + " " + case["case"]["summary"]
    return case, resolve_identity(docs, statements, context=ctx, relief=relief)


@pytest.mark.parametrize("filename,posture,seed", [
    ("C1-employee-b.json", "disclosed_representative", "N1"),
    ("C2-director-b.json", "disclosed_representative", "N1"),
    ("C3-guarantee-a.json", "personal_guarantor", "P2"),
    ("C4-unauthorised-b.json", "contracting_entity", "N2"),
    ("C5-authorised-a.json", "contracting_entity", "P1"),
    ("C6-ambiguous-insufficient.json", "unknown", None),
])
def test_capacity_cases_resolve_to_the_right_posture(filename, posture, seed):
    _, ident = resolve_case(CAP / filename)
    assert ident.posture["B"].bound_as == posture, ident.posture["B"].summary
    if seed:
        assert seed in ident.seeds, list(ident.seeds)
    if posture == "unknown":
        assert ident.posture["B"].capacity_in_issue is True
        assert not ident.seeds


def test_w13_notice_identifies_the_principal_and_the_former_agent():
    _case, ident = resolve_case(V3 / "W13-b.json")
    assert ident.posture["B"].bound_as == "contracting_entity"
    assert "N2" in ident.seeds
    # the principal is the wholesaler that gave notice; the actor is the former salesman
    names = " ".join(e.name for e in ident.entities).lower()
    assert "royal ceramics" in names and "vikas" in names
    # every relationship carries provenance
    assert all(r.provenance and r.provenance[0].quote for r in ident.relationships)


def test_f14_shop_name_with_respondents_own_conduct_is_admitted_not_blocked():
    _, ident = resolve_case(V4 / "F14-a.json")
    p = ident.posture["B"]
    assert p.capacity_in_issue is False
    assert p.bound_as == "contracting_entity"
    assert {"P4", "P5"} & set(ident.seeds)
    # the trading name exists, but its owner is not claimed to be established by the name alone
    assert any("trading name" in a for a in ident.provisional_assumptions)


def test_f16_owner_and_tenant_roles_are_distinguished():
    _, ident = resolve_case(V4 / "F16-b.json")
    b = ident.binding("B")
    assert b and "Subramaniam" in b.display_name
    assert ident.posture["B"].bound_as == "contracting_entity"


def test_f03_buyer_and_seller_are_not_swapped():
    _, ident = resolve_case(V4 / "F03-both.json")
    b = ident.binding("B")
    assert b and "Meera" in b.display_name  # respondent is the buyer that rejected lot 2


def test_a_bare_trading_name_does_not_establish_its_owner_but_own_words_admit_the_dealing():
    docs = {1: {"text": "INVOICE of Sharma Traders, Jaipur. Buyer: Amit. Rs 5,000.", "stance": "admitted"}}
    # respondent says nothing identifying itself: owner stays unknown, no admission seed
    ident = resolve_identity(docs, {"A": "I paid Sharma Traders.", "B": "The goods were fine."})
    assert any("trading name" in a for a in ident.provisional_assumptions)
    # now the respondent's own message performs the contract: conduct admission
    docs[2] = {"text": "Message from Sharma Traders: We will repair your item under our warranty.", "stance": "admitted"}
    ident2 = resolve_identity(docs, {"A": "I paid.", "B": "We will look into the repair."})
    assert ident2.posture["B"].capacity_in_issue is False
    assert {"P4", "P5"} & set(ident2.seeds)


def test_silence_is_not_an_admission_and_an_unchallenged_allegation_is_not_established():
    docs = {1: {"text": "Invoice of an unnamed shop for Rs 1,000.", "stance": "admitted"}}
    ident = resolve_identity(docs, {"A": "The respondent shop sold me the item.", "B": ""})
    # no respondent conduct, no named counterparty: identity stays open rather than guessed
    assert ident.posture["B"].capacity_in_issue is True
    assert not ident.seeds


def test_every_entity_and_relationship_has_an_id_and_relationships_reference_entities():
    _, ident = resolve_case(CAP / "C1-employee-b.json")
    ids = {e.id for e in ident.entities}
    assert all(r.from_entity in ids and r.to_entity in ids for r in ident.relationships)
    assert all(r.id.startswith("R") for r in ident.relationships)
