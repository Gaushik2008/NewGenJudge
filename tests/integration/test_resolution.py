from datetime import date

from ngj.jurisdiction_engine import rules


def test_settlement_needs_both_parties_and_tracks_obligations(client, two_party_case, signup):
    case_id, a, b = two_party_case
    body = {"kind": "instalments", "terms": "B pays Rs 24,000 in three monthly instalments; A withdraws the claim.",
            "amount": "24000.00", "obligations": [{"by_side": "B", "description": "Pay Rs 8,000", "due": "2027-01-31"}]}
    s = client.post(f"/cases/{case_id}/settlements", json=body, headers=a).json()
    assert s["status"] == "proposed" and s["approved_by_sides"] == ["A"] and "reviewed by a qualified lawyer" in s["note"]
    url = f"/cases/{case_id}/settlements/{s['id']}"
    # A approving again does not make it accepted; obligations cannot be tracked yet
    assert client.post(f"{url}/decision", json={"approve": True}, headers=a).json()["status"] == "proposed"
    assert client.post(f"{url}/obligations/1", headers=b).status_code == 409
    assert client.post(f"{url}/decision", json={"approve": True}, headers=signup("m")).status_code == 404
    assert client.post(f"{url}/decision", json={"approve": True}, headers=b).json()["status"] == "accepted"
    assert client.post(f"{url}/decision", json={"approve": False}, headers=b).status_code == 409
    assert client.post(f"{url}/obligations/1", headers=a).status_code == 409        # A cannot mark B's duty done
    assert client.post(f"{url}/obligations/1", headers=b).json()["obligations"][0]["done_at"]
    assert client.post(f"{url}/obligations/1", headers=a).json()["obligations"][0]["confirmed_at"]
    events = [e["type"] for e in client.get(f"/cases/{case_id}/audit", headers=a).json()]
    assert events.count("settlement.decision") == 2 and "settlement.obligation_updated" in events


def test_rejection_ends_a_proposal(client, two_party_case):
    case_id, a, b = two_party_case
    s = client.post(f"/cases/{case_id}/settlements", headers=b,
                    json={"kind": "repair", "terms": "B completes the checkout feature by month end."}).json()
    assert client.post(f"/cases/{case_id}/settlements/{s['id']}/decision", json={"approve": False}, headers=a).json()["status"] == "rejected"


def test_settlement_zone_reveals_only_overlap(client, two_party_case):
    case_id, a, b = two_party_case
    client.put(f"/cases/{case_id}/settlement-range", json={"amount": "20000"}, headers=a)
    assert client.get(f"/cases/{case_id}/settlement-zone", headers=b).json() == {"both_recorded": False, "overlap": None}
    client.put(f"/cases/{case_id}/settlement-range", json={"amount": "15000"}, headers=b)
    z = client.get(f"/cases/{case_id}/settlement-zone", headers=b).json()
    assert z["overlap"] is False and "20000" not in str(z) and "15000" not in str(z)
    client.put(f"/cases/{case_id}/settlement-range", json={"amount": "22000"}, headers=b)
    assert client.get(f"/cases/{case_id}/settlement-zone", headers=a).json()["overlap"] is True


def test_case_calculations_are_saved_and_reported(client, ready_case):
    case_id, a, b, inv, _ = ready_case
    c = client.post(f"/cases/{case_id}/calculations", headers=a, json={
        "kind": "simple_interest", "amount": "30000", "annual_rate_percent": "18", "start": "2026-03-15",
        "end": "2026-12-15", "basis": "Rate stated on the invoice", "evidence_ids": [inv]}).json()
    assert c["result"] == "4068.49" and c["inputs"]["days"] == 275
    assert client.post(f"/cases/{case_id}/calculations", headers=a, json={"kind": "simple_interest", "amount": "1"}).status_code == 422
    p = client.post(f"/cases/{case_id}/proceedings", json={"skip_human": True}, headers=a).json()
    report = client.get(f"/proceedings/{p['id']}/report", headers=b).json()
    assert report["calculations"][0]["result"] == "4068.49"
    assert "not a prediction" in report["calculations"][0]["note"]


def test_jurisdiction_pointers_come_from_the_corpus(client, signup, session):
    from ngj.cases.models import Case
    a = signup("c")
    case = client.post("/cases", headers=a, json={
        "title": "Defective washing machine", "state": "Tamil Nadu", "dispute_date": "2025-01-10",
        "summary": "I bought a washing machine that was defective; the seller refuses a refund despite the warranty."}).json()
    row = session.get(Case, case["id"])
    j = rules.assess(session, row, today=date(2026, 12, 25))
    forums = {f["forum"]: f for f in j["forums"]}
    assert {"Consumer Commission", "Civil court", "Mediation"} <= set(forums)
    assert all(p["source_url"].startswith("https://indiacode.gov.in/") for f in j["forums"] for p in f["provisions"])
    assert "monetary limit" in forums["Consumer Commission"]["check"]            # never a hard-coded figure
    lim = j["limitation"][0]
    assert lim["provision"]["number"] == "69" and lim["last_day"] == "2027-01-10" and lim["status"] == "within_time"
    late = rules.assess(session, row, today=date(2027, 1, 11))["limitation"][0]
    assert late["status"] == "out_of_time_unless_delay_condoned"
    assert j["requires_review"] is True


def test_limitation_is_not_guessed_for_contract_claims(client, two_party_case, session):
    from ngj.cases.models import Case
    j = rules.assess(session, session.get(Case, two_party_case[0]))
    assert j["limitation"][0]["status"] == "not_computed"
    assert any("Limitation has not been computed" in f for f in j["flags"])
