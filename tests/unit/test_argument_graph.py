"""Argument graph: standing follows the attacks, an unsupported assertion defeats nothing, and a concession is not a rebuttal."""
from ngj.debate_engine.argument_graph import build


def arg(ref, side, kind, issue="I1", responds_to=None, ground=None, outcome=None, basis="evidence", evidence=(1,)):
    return {"ref": ref, "side": side, "kind": kind, "issue_id": issue, "claim": ref, "basis": basis, "responds_to": responds_to, "ground": ground,
            "outcome": outcome, "refs": {"evidence_ids": list(evidence), "statutes": [], "judgments": [], "support": {"classification": "directly_supported"}}}


def test_standing_after_challenges_and_rebuttals():
    g = build([arg("A-open-1", "A", "opening"), arg("B-open-1", "B", "opening"),
               arg("B-chal-1", "B", "challenge", responds_to="A-open-1", ground="contradictory_evidence"),     # stands unanswered: A's point is defeated
               arg("A-chal-1", "A", "challenge", responds_to="B-open-1", ground="unsupported_fact"),
               arg("B-reb-1", "B", "rebuttal", responds_to="A-chal-1", outcome="refuted")])                    # B refutes it: B's point is reinstated
    assert g["defeated"] == ["A-chal-1", "A-open-1"] and "B-open-1" in g["defensible"] and g["undecided"] == []
    kinds = {(e["from"], e["type"]) for e in g["edges"]}
    assert ("A-chal-1", "undercuts") in kinds and ("B-chal-1", "rebuts") in kinds


def test_an_unsupported_assertion_defeats_nothing_and_a_concession_leaves_the_challenge_standing():
    g = build([arg("A-open-1", "A", "opening"), arg("B-chal-1", "B", "challenge", responds_to="A-open-1", basis="allegation", evidence=())])
    assert g["defensible"] == ["A-open-1", "B-chal-1"] and g["defeated"] == []        # the bare assertion attacks nothing
    g = build([arg("A-open-1", "A", "opening"), arg("B-chal-1", "B", "challenge", responds_to="A-open-1"),
               arg("A-reb-1", "A", "rebuttal", responds_to="B-chal-1", outcome="conceded")])
    assert g["defeated"] == ["A-open-1"] and g["challenges_conceded_by_the_other_side"] == ["B-chal-1"]


def test_mutual_attack_is_left_undecided_and_marks_the_issue_as_open():
    g = build([arg("A-open-1", "A", "opening", responds_to="B-open-1"), arg("B-open-1", "B", "opening", responds_to="A-open-1")])
    assert g["undecided"] == [] and g["issues_with_material_disagreement"] == ["I1"]      # openings do not attack; both stand, so the issue is open
    g = build([arg("X", "A", "challenge", responds_to="Y"), arg("Y", "B", "challenge", responds_to="X")])
    assert g["undecided"] == ["X", "Y"] and g["issues_with_material_disagreement"] == ["I1"]
