import json

from sqlalchemy import select

from ngj.agents.mock_script import default_script
from ngj.agents.provider import MockProvider
from ngj.debate_engine.models import Argument, Proceeding
from ngj.orchestration.runner import advance
from ngj.precedent_engine.models import Judgment
from ngj.replay.engine import packets, start


def test_packet_is_tied_to_the_real_report(session):
    pk = packets()["maula-bux-1969"]
    j = session.scalar(select(Judgment).where(Judgment.key == "maula-bux-1969"))
    pages = {p.scr_page for p in j.pages}
    cited = {pg for d in pk["documents"] for pg in d["scr_pages"]} | {pg for i in pk["issues"] for pg in i["scr_pages"]}
    assert cited <= pages
    text = " ".join(p.text for p in j.pages)
    for fact in ("10,000", "8,500", "18,500", "potatoes", "Appeal allowed"):
        assert fact in text
    # the packet the agents see must not give the result away
    visible = json.dumps([pk["title"], pk["summary"], pk["statements"], [[d["title"], d["text"]] for d in pk["documents"]],
                          [i["question"] for i in pk["issues"]]])
    for giveaway in ("Maula", "Union of India", "Supreme Court", "appeal allowed", "set aside", "3%", "1970", "SCR"):
        assert giveaway.lower() not in visible.lower(), giveaway


def test_replay_freezes_the_law_and_hides_the_target(client, signup, session):
    a = signup("historian")
    assert [r["key"] for r in client.get("/replay", headers=a).json()] == ["maula-bux-1969", "murlidhar-chiranjilal-1961"]
    assert client.post("/replay/not-a-case", headers=a).status_code == 404
    p = client.post("/replay/maula-bux-1969", headers=a).json()
    got = client.get(f"/proceedings/{p['id']}", headers=a).json()
    assert got["status"] == "completed", got["error"]
    assert any(label.startswith("HISTORICAL REPLAY") for label in got["labels"])
    row = session.get(Proceeding, p["id"])
    retrieved = {j["key"]: j["decision_date"] for side in ("A", "B") for j in row.state["research"][side]["judgments"]}
    retrieved |= {j["key"]: j["decision_date"] for j in row.state["judge_research"]["judgments"]}
    assert retrieved and "maula-bux-1969" not in retrieved and all(d < "1969-08-19" for d in retrieved.values())
    assert [i["question"] for i in got["state"]["issues"]] == [i["question"] for i in packets()["maula-bux-1969"]["issues"]]
    c = client.get(f"/proceedings/{p['id']}/replay", headers=a).json()
    assert c["actual_outcome"]["disposition"] == "Appeal allowed" and c["target"]["citation"] == "1970 1 SCR 928"
    assert c["contamination_controls"]["later_or_target_judgments_cited"] == []
    assert len(c["issues"]) == 3 and all(i["court_favoured"] == "A" for i in c["issues"])
    assert any("not show the reasoning is legally correct" in x for x in c["limitations"])
    assert client.get(f"/proceedings/{p['id']}/replay", headers=signup("other")).status_code == 404


def test_reveal_is_refused_until_the_replay_finishes(client, signup, session):
    a = signup("early")
    user_id = a["x-id"]
    from ngj.cases.models import User
    p = start(session, session.get(User, user_id), "maula-bux-1969")
    assert client.get(f"/proceedings/{p.id}/replay", headers=a).status_code == 409


def test_an_agent_cannot_cite_the_target_or_later_cases(client, signup, session):
    from ngj.cases.models import User

    def time_traveller(agent, schema, ctx):
        out = default_script(agent, schema, ctx)
        if schema.__name__ == "Opening":
            out["points"][0]["judgments"] = [{"key": "maula-bux-1969", "scr_page": 933}, {"key": "kailash-nath-2015"}]
            out["points"].append({**out["points"][0], "judgments": [],
                                  "claim": "This very point was decided in [1970] 1 SCR 928."})
        return out

    a = signup("tt")
    p = start(session, session.get(User, a["x-id"]), "maula-bux-1969")
    p = advance(session, p.id, MockProvider(time_traveller))
    assert p.status == "completed"
    stored = json.dumps([[x.claim, x.refs] for x in session.scalars(select(Argument).where(Argument.proceeding_id == p.id))])
    assert "maula-bux" not in stored and "kailash-nath" not in stored and "928" not in stored
    problems = " ".join(pr for r in p.state["rejected"] for pr in r["problems"])
    assert "maula-bux-1969" in problems and "kailash-nath-2015" in problems and "1 SCR 928" in problems


def test_every_packet_passes_the_leakage_check_and_cites_real_pages(session):
    from ngj.replay.engine import leakage
    for key, pk in packets().items():
        j = session.scalar(select(Judgment).where(Judgment.key == key))
        assert j is not None, key
        assert leakage(pk, j) == [], key
        pages = {p.scr_page for p in j.pages}
        assert {pg for d in pk["documents"] for pg in d["scr_pages"]} | {pg for i in pk["issues"] for pg in i["scr_pages"]} <= pages
        assert pk["outcome"]["disposition"].lower() in (j.disposal_nature or "").lower().replace("appeal(s)", "appeal")
    # a packet that names the case is refused
    j = session.scalar(select(Judgment).where(Judgment.key == "maula-bux-1969"))
    bad = json.loads(json.dumps(packets()["maula-bux-1969"]))
    bad["summary"] += " This is the well-known Maula Bux matter where the appeal was set aside."
    assert {"maula", "set aside"} <= set(leakage(bad, j))


def test_second_packet_replays_with_nothing_available_before_1961(client, signup):
    a = signup("h2")
    p = client.post("/replay/murlidhar-chiranjilal-1961", headers=a).json()
    c = client.get(f"/proceedings/{p['id']}/replay", headers=a).json()
    assert c["target"]["citation"] == "1962 1 SCR 653" and c["actual_outcome"]["disposition"] == "Appeal allowed"
    assert c["contamination_controls"]["judgments_available_at_the_time"] == 1          # only the 1960 report predates it
    assert c["contamination_controls"]["later_or_target_judgments_cited"] == []
    assert [i["court_favoured"] for i in c["issues"]] == ["B", "B", "not_decided"]
    assert c["issues"][2]["comparison"] == "the court did not decide this issue"


def test_replay_candidates_are_prepared_by_rule_and_gated_by_review(client, signup, session):
    from ngj.replay.candidates import build
    r = signup("cand")
    listing = client.get("/replay/candidates", headers=r).json()
    assert listing["count"] >= 5 and listing["approved_for_evaluation"] == 0 and "not verified evaluation packets" in listing["note"]
    item = next(c for c in listing["items"] if c["key"] == "kailash-nath-2015")
    assert item["review_status"] == "unreviewed_candidate" and item["usable_for_evaluation"] is False
    assert "hidden_until_reveal" not in item and item["leakage_report"]["clean"]
    j = session.scalar(select(Judgment).where(Judgment.key == "kailash-nath-2015"))
    facts = item["facts"].lower()
    for giveaway in ("kailash", "delhi development", "held:", "set aside", "appeal allowed", "s.c.r", "insc", "gogoi", "nariman", "civil appeal no"):
        assert giveaway not in facts, giveaway
    assert "party a" in facts and len(item["facts"]) > 600
    assert build(session, j)["hidden_until_reveal"]["title"] == j.title           # the identity is kept, but only server-side
    # an unreviewed candidate cannot be run
    assert client.post("/replay/kailash-nath-2015", headers=r).status_code == 409
    # approval by a declared reviewer makes it runnable, and the run is labelled as a candidate packet
    client.put("/review/declaration", json={"declaration": "Self-declared reviewer for a test"}, headers=r)
    bare = client.post("/review", json={"target_type": "replay_packet", "target_id": "kailash-nath-2015", "verdict": "approved"}, headers=r)
    assert bare.status_code == 422 and "later_judgments_excluded" in bare.json()["detail"]      # approval needs every check confirmed
    from ngj_api.review import REPLAY_CHECKS
    ok = client.post("/review", json={"target_type": "replay_packet", "target_id": "kailash-nath-2015", "verdict": "approved",
                                      "checks": list(REPLAY_CHECKS)}, headers=r)
    assert "Checks confirmed by the reviewer: factual_completeness" in ok.json()["note"]
    assert ok.status_code == 201
    p = client.post("/replay/kailash-nath-2015", headers=r).json()
    c = client.get(f"/proceedings/{p['id']}/replay", headers=r).json()
    assert c["packet_kind"] == "candidate prepared by rule, reviewer-approved" and c["reporter_holdings"] and c["our_findings"]
    assert c["contamination_controls"]["later_or_target_judgments_cited"] == []
    assert client.post("/review", json={"target_type": "replay_packet", "target_id": "no-such-case", "verdict": "approved"}, headers=r).status_code == 404
    # withdraw the approval so other tests see a clean slate
    client.post("/review", json={"target_type": "replay_packet", "target_id": "kailash-nath-2015", "verdict": "needs_more_work"}, headers=r)
    assert client.post("/replay/kailash-nath-2015", headers=r).status_code == 409
