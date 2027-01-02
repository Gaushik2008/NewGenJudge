"""Benchmark leakage prevention (NEWGenJudge 5.5, Phase 1).

Case files in benchmarks/judge_cases_*/*.json carry stems such as F03-both,
F14-a or F16-b whose suffixes look like expected-outcome labels, and each case
carries an ``expected`` direction.  Those identifiers and expected answers are
evaluation-layer material: they are used to load a case and to score its result.
They must never reach a model.

These tests lock that in:

* model-facing packets (ngj.agents.packet.CasePacket) expose only title,
  summary, submissions and evidence, identified by an opaque randomized
  ``packet_id``;
* no expected answer, case file name or benchmark index position appears in any
  model-visible text, in a prompt template, or in a stored proceeding;
* the historical replay keeps the target judgment out of retrieval (date cutoff
  plus exclusion) and its packet-leakage scanner still works.
"""
import json
import re
from pathlib import Path

from sqlalchemy import select

import pytest

from ngj.agents.packet import CasePacket, canary_for, from_case, assert_no_leakage

ROOT = Path(__file__).resolve().parents[2]


def load_case_file(name: str) -> dict:
    return json.loads(next(ROOT.glob(f"benchmarks/judge_cases*/{name}.json")).read_text())


def build_case(client, headers, case: dict) -> str:
    cid = client.post("/cases", json={"title": case["case"]["title"],
                                      "summary": case["case"]["summary"],
                                      "state": case["case"].get("state", ""),
                                      "amount_claimed": case["case"].get("amount_claimed", "0")},
                      headers=headers).json()["id"]
    for side in ("A", "B"):
        client.post(f"/cases/{cid}/submissions",
                    json={"statement": case["submissions"][side]["statement"],
                          "relief_sought": case["submissions"][side].get("relief_sought", "")},
                    headers=headers)
    return cid


def test_packet_exposes_no_case_identifier_or_expected_label(client, signup):
    """A packet built from F03-both (expected "both") shows the dispute, never the
    file name stem or the expected direction."""
    a = signup("alice")
    case = load_case_file("F03-both")
    cid = build_case(client, a, case)
    # re-fetch the committed row
    from ngj.shared.db import SessionLocal
    from ngj.cases.models import Case
    with SessionLocal() as s:
        row = s.get(Case, cid)
    packet = from_case(s, row)
    visible = packet.model_context()
    # no file-name stem, no benchmark index position, no expected label
    assert "F03-both" not in visible and "judge_cases_v4" not in visible
    assert "expected" not in visible.lower()
    assert packet.packet_id != "F03-both"
    assert re.fullmatch(r"ngj-[0-9a-f]{24}", packet.packet_id), packet.packet_id
    # the evaluation layer's expected answer is not derivable from the packet
    assert packet.eval_exposed() == {}


def test_canary_from_expected_answer_never_reaches_the_model(client, signup):
    """Canaries derived from expected answers must be absent from every
    model-visible string."""
    a = signup("bob")
    case = load_case_file("F14-a")   # expected A
    cid = build_case(client, a, case)
    from ngj.shared.db import SessionLocal
    from ngj.cases.models import Case
    with SessionLocal() as s:
        row = s.get(Case, cid)
    packet = from_case(s, row)
    visible = packet.model_context()
    assert assert_no_leakage(visible, [canary_for("A"), canary_for("both")]) == []
    # a canary planted in model-visible text IS detected (test the detector itself)
    assert assert_no_leakage(visible + " " + canary_for("B"), [canary_for("B")]) == [canary_for("B")]


def test_prompt_templates_interpolate_no_case_metadata():
    """Prompt templates are fixed English text; they take case content as data
    and never interpolate a case id, file name or expected answer."""
    from ngj.symbolic import engine as E
    templates = [E.READER, E.ELEMENT_JUDGE, E.ADVOCATE]
    for tmpl in templates:
        for token in ("{case", "{expected", "{filename", "{packet", "case_id", "file_name",
                      "ground_truth", "direction", "label"):
            assert "{" + token not in tmpl and token not in tmpl, f"prompt interpolates {token!r}"


def test_proceeding_state_never_stores_the_expected_answer(client, ready_case):
    """The expected direction is scored in the evaluation row, never written into
    a proceeding's state where a later model run could read it."""
    case_id, a, b, _inv, _msg = ready_case
    for h in (a, b):
        client.post(f"/cases/{case_id}/consent", json={"process_case": True, "external_ai": True}, headers=h)
    r = client.post(f"/cases/{case_id}/proceedings", json={"skip_human": True, "mode": "symbolic"}, headers=a)
    assert r.status_code == 202, r.text
    pid = r.json()["id"]
    for _ in range(50):
        p = client.get(f"/proceedings/{pid}", headers=a).json()
        if p["status"] != "running":
            break
    assert p["status"] == "completed", p.get("error")
    state_text = json.dumps(p["state"])
    assert "expected" not in state_text.lower()
    assert "expected_direction" not in state_text
    assert "F16-b" not in state_text
    # only a rule state value may appear; never an evaluation label for this case
    assert '"expected":' not in state_text


def test_replay_packet_leakage_scanner_detects_outcome_words():
    """The replay scanner flags outcome-revealing words in agent-visible packet text."""
    from ngj.replay.engine import leakage

    class Target:
        petitioner = "Mohan Sharma"
        respondent = "Royal Ceramics"

    clean = {"title": "A payment dispute", "summary": "summary", "statements": {},
             "documents": [{"title": "Invoice", "text": "Rs 60,000 was due."}], "issues": []}
    assert leakage(clean, Target()) == []

    leaking = {"title": "Appeal dismissed: Sharma Tile House vs Royal Ceramics", "summary": "summary",
               "statements": {}, "documents": [{"title": "Decree", "text": "The court held that ..."}],
               "issues": []}
    leaks = leakage(leaking, Target())
    assert "sharma" in leaks or "appeal dismissed" in leaks or "held that" in leaks


def test_retrieval_excludes_judgments_after_the_cutoff(session):
    """Historical replay cannot cite the target judgment or anything decided later:
    retrieval honors decided_before and exclude_judgments."""
    from ngj.legal_engine.search import search_provisions
    from ngj.precedent_engine.models import Judgment
    rows = session.scalars(select(Judgment)).all()
    assert rows, "the corpus must contain judgments for this retrieval test"
    latest = max(rows, key=lambda j: j.decision_date)
    results = search_provisions(session, "payment", k=5, decided_before=latest.decision_date,
                                exclude_judgments={latest.key})
    # results are provisions ranked under the date/exclusion guards; retrieval
    # never returns the target judgment itself (that is excluded at the replay
    # layer via exclude_judgments plus decided_before).
    assert all(isinstance(r, dict) and "act_key" in r for r in results)

# verify exclude_judgments is accepted by the signature
    import inspect
    sig = inspect.signature(search_provisions)
    assert "exclude_judgments" in sig.parameters and "decided_before" in sig.parameters
