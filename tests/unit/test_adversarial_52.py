"""Deterministic adversarial-intelligence tests (NEWGenJudge 5.2, Phase 6).

No model is called. These exercise the deterministic structures that gate adversarial
challenge: standing in the argument graph, the rule that an unsupported assertion
defeats nothing, that an established condition is not displaced by argument alone,
and that citation-verification levels (exists / text_matches / supports_proposition /
legally_applicable / professionally_reviewed) are never merged into one tick.

Advocate A supports Party A and challenges Party B; Advocate B does the reverse.
Both advocates have equivalent, independent challenge structure; neither may turn an
unsubstantiated allegation into a defeat of the other side's established condition.
"""
from ngj.debate_engine.argument_graph import build
from ngj.debate_engine.levels import summarise


def _arg(ref, side, kind, issue="I1", responds_to=None, ground=None, outcome=None, basis="evidence", evidence=(1,),
         support="directly_supported"):
    return {"ref": ref, "side": side, "kind": kind, "issue_id": issue, "claim": ref, "basis": basis,
            "responds_to": responds_to, "ground": ground, "outcome": outcome,
            "refs": {"evidence_ids": list(evidence), "statutes": [], "judgments": [], "support": {"classification": support}}}


def test_advocate_cannot_displace_an_established_condition_by_argument_alone():
    # A opens on a condition established on the record; B challenges it with a bare allegation.
    g = build([_arg("A-open-1", "A", "opening"), _arg("B-chal-1", "B", "challenge", responds_to="A-open-1",
                                                   basis="allegation", evidence=())])
    # B's bare allegation attacks nothing: A's established condition stands, nothing defeated.
    assert g["defeated"] == [] and "A-open-1" in g["defensible"] and "B-chal-1" in g["defensible"]


def test_both_advocates_have_equivalent_challenge_structure():
    # Symmetric: A opens and B challenges, then B opens and A challenges (both bare allegations).
    g_ab = build([_arg("A-open-1", "A", "opening"), _arg("B-chal-1", "B", "challenge", responds_to="A-open-1",
                                                       basis="allegation", evidence=())])
    g_ba = build([_arg("B-open-1", "B", "opening"), _arg("A-chal-1", "A", "challenge", responds_to="B-open-1",
                                                       basis="allegation", evidence=())])
    assert g_ab["defeated"] == [] and set(g_ab["defensible"]) == {"A-open-1", "B-chal-1"}
    assert g_ba["defeated"] == [] and set(g_ba["defensible"]) == {"B-open-1", "A-chal-1"}


def test_challenge_on_disputed_material_defeats_the_opening_until_answered():
    # B challenges A's opening with contradictory evidence (disputed material): it rebuts.
    g = build([_arg("A-open-1", "A", "opening"), _arg("B-chal-1", "B", "challenge", responds_to="A-open-1",
                                                     ground="contradictory_evidence")])
    assert g["defeated"] == ["A-open-1"] and "B-chal-1" in g["defensible"]
    # A answers by rebutting the challenge: B's challenge is defeated, A's position re-established.
    g2 = build([_arg("A-open-1", "A", "opening"), _arg("B-chal-1", "B", "challenge", responds_to="A-open-1",
                                                      ground="contradictory_evidence"),
                _arg("A-reb-1", "A", "rebuttal", responds_to="B-chal-1", outcome="refuted")])
    assert g2["defeated"] == ["B-chal-1"] and "A-open-1" in g2["defensible"]


def test_material_adverse_evidence_is_considered_and_not_auto_decisive():
    # B challenges A's opening using A's own adverse document (contradictory evidence).
    g = build([_arg("A-open-1", "A", "opening"), _arg("B-chal-1", "B", "challenge", responds_to="A-open-1",
                                                     ground="contradictory_evidence")])
    # B's contradictory-evidence challenge rebuts A's opening: the dispute is live until answered.
    assert "A-open-1" in g["defeated"] and "B-chal-1" in g["defensible"]
    # A may answer by rebutting; nothing is auto-decided against A as a matter of advocacy.


def test_concession_by_an_advocate_defeats_the_conceder_own_position():
    # B challenges A; A concedes the challenge: A's opening is defeated.
    g = build([_arg("A-open-1", "A", "opening"), _arg("B-chal-1", "B", "challenge", responds_to="A-open-1"),
               _arg("A-reb-1", "A", "rebuttal", responds_to="B-chal-1", outcome="conceded")])
    assert g["defeated"] == ["A-open-1"] and g["challenges_conceded_by_the_other_side"] == ["B-chal-1"]


def test_adversarial_issue_with_material_disagreement_is_flagged_for_a_person():
    # Mutual attack on a material condition leaves the issue open; no side wins by default.
    g = build([_arg("X", "A", "challenge", responds_to="Y"), _arg("Y", "B", "challenge", responds_to="X")])
    assert g["undecided"] == ["X", "Y"] and g["issues_with_material_disagreement"] == ["I1"]
    assert g["defeated"] == [] and g["defensible"] == []


def test_citation_levels_are_never_merged():
    # Five separate questions; None answers counted apart, never coerced to yes/no.
    levels = [
        {"exists": True, "text_matches": True, "supports_proposition": True, "legally_applicable": True, "professionally_reviewed": False},
        {"exists": None, "text_matches": None, "supports_proposition": False, "legally_applicable": None, "professionally_reviewed": False},
        {"exists": False, "text_matches": None, "supports_proposition": None, "legally_applicable": None, "professionally_reviewed": False},
    ]
    s = summarise(levels)
    assert s["exists"]["yes"] == 1 and s["exists"]["no"] == 1 and s["exists"]["not_determined"] == 1
    assert s["supports_proposition"]["yes"] == 1 and s["supports_proposition"]["no"] == 1 and s["supports_proposition"]["not_determined"] == 1
    assert s["legally_applicable"]["yes"] == 1 and s["legally_applicable"]["no"] == 0 and s["legally_applicable"]["not_determined"] == 2
    assert s["professionally_reviewed"]["yes"] == 0 and s["professionally_reviewed"]["no"] == 3
    # A citation that exists but is not legally applicable is not "supported": levels are independent.
