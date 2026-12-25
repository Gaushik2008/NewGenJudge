"""Security regression tests. Each test attacks one control named in SECURITY.md."""
import io
import json
from datetime import timedelta

import pytest
from sqlalchemy import select, text, update

from ngj.agents.provider import MockProvider
from ngj.cases.models import AuditEvent, Invitation, SessionToken, User, now
from ngj.orchestration.runner import advance
from tests.conftest import FREELANCE

SQLI = ["' OR '1'='1", "'; DROP TABLE users; --", "1 UNION SELECT password_hash FROM users", "\\'; SELECT pg_sleep(5); --"]
XSS = '<script>alert(1)</script><img src=x onerror=alert(2)>'


# ---- injection --------------------------------------------------------------------------------
@pytest.mark.parametrize("payload", SQLI)
def test_sql_injection_strings_are_data_everywhere(client, signup, session, payload):
    a = signup("sqli")
    assert client.post("/auth/login", json={"email": payload, "password": payload}).status_code in (401, 422)
    assert client.get(f"/cases/{payload}", headers=a).status_code == 404
    assert client.get(f"/proceedings/{payload}", headers=a).status_code == 404
    assert client.get(f"/legal/acts/{payload}/provisions").status_code == 404
    assert client.get("/legal/search", params={"q": payload}).status_code == 200
    assert client.get("/legal/judgments/search", params={"q": payload}).status_code == 200
    r = client.post("/cases", headers=a, json={**FREELANCE, "title": f"Invoice {payload}"})
    assert r.status_code == 201 and r.json()["title"] == f"Invoice {payload}".strip()
    assert session.execute(text("select count(*) from users")).scalar() > 0          # the table is still there


def test_script_in_user_text_is_never_served_as_live_html(client, two_party_case):
    case_id, a, b = two_party_case
    client.post(f"/cases/{case_id}/submissions", headers=a, json={"statement": f"The contract invoice is unpaid. {XSS}"})
    client.post(f"/cases/{case_id}/submissions", headers=b, json={"statement": "The contract work was incomplete."})
    e = client.post(f"/cases/{case_id}/evidence", headers=a, data={"title": XSS, "kind": "other"},
                    files={"file": ("x.html", io.BytesIO(f"<html><body>{XSS}</body></html>".encode()), "text/html")}).json()
    served = client.get(f"/cases/{case_id}/evidence/{e['id']}/file", headers=b)
    assert served.headers["content-type"].startswith("text/plain")                    # sniffed type, not the claimed one
    assert served.headers["x-content-type-options"] == "nosniff" and "sandbox" in served.headers["content-security-policy"]
    p = client.post(f"/cases/{case_id}/proceedings", json={"skip_human": True, "mode": "express"}, headers=a).json()
    html = client.get(f"/proceedings/{p['id']}/report?format=html", headers=a)
    assert "<script>alert(1)" not in html.text and "onerror=alert" not in html.text.replace("&lt;", "<").split("<img")[0]
    assert "&lt;script&gt;" in html.text and "default-src 'none'" in html.headers["content-security-policy"]


def test_no_route_accepts_a_url_to_fetch(client):
    spec = client.get("/openapi.json").json()
    names = {p["name"].lower() for ops in spec["paths"].values() for op in ops.values() for p in op.get("parameters", [])}
    props = {k.lower() for s in spec["components"]["schemas"].values() for k in s.get("properties", {})}
    assert not {n for n in names | props if "url" in n or "uri" in n or n in ("host", "callback", "webhook")}


# ---- sessions ---------------------------------------------------------------------------------
def test_tokens_and_passwords_are_never_stored_in_the_clear(client, signup, session):
    a = signup("store")
    raw = a["Authorization"].split()[1]
    assert session.scalar(select(SessionToken).where(SessionToken.token_hash == raw)) is None
    assert all(raw not in t for (t,) in session.execute(select(SessionToken.token_hash)))
    user = session.get(User, a["x-id"])
    assert user.password_hash.startswith("$argon2id$") and "correct horse" not in user.password_hash
    me = client.get("/auth/me", headers=a).json()
    assert set(me) == {"id", "email", "display_name", "is_admin"}


def test_expired_and_reused_sessions_are_refused(client, signup, session):
    a = signup("exp")
    session.execute(update(SessionToken).where(SessionToken.user_id == a["x-id"]).values(expires_at=now() - timedelta(seconds=1)))
    session.commit()
    assert client.get("/auth/me", headers=a).status_code == 401
    assert client.get("/cases", headers=a).status_code == 401
    b = signup("reuse")
    client.post("/auth/logout", headers=b)
    assert client.get("/cases", headers=b).status_code == 401
    for bad in ("Bearer ", "Bearer null", "Basic abc", "bearer " + "a" * 43, ""):
        assert client.get("/cases", headers={"Authorization": bad}).status_code == 401


def test_registration_and_proceeding_starts_are_rate_limited(client, ready_case):
    codes = [client.post("/auth/register", json={"email": f"flood{i}@example.com", "display_name": "x",
                                                 "password": "correct horse 42"}).status_code for i in range(12)]
    assert codes.count(201) <= 10 and codes[-2:] == [429, 429]   # the fixture's own two sign-ups count too
    case_id, a, *_ = ready_case
    seen = set()
    for _ in range(32):
        seen.add(client.post(f"/cases/{case_id}/proceedings", json={"skip_human": True, "mode": "express"}, headers=a).status_code)
    assert 429 in seen


# ---- invitations and privilege ----------------------------------------------------------------
def test_invitations_cannot_be_forged_escalated_or_used_late(client, two_party_case, signup, session):
    case_id, a, _b = two_party_case
    outsider = signup("out")
    assert client.post(f"/cases/{case_id}/invitations", json={"email": outsider["x-email"], "role": "party_a"}, headers=a).status_code == 422
    assert client.post(f"/cases/{case_id}/invitations", json={"email": outsider["x-email"], "role": "administrator"}, headers=a).status_code == 422
    assert client.post(f"/cases/{case_id}/invitations", json={"email": outsider["x-email"], "role": "party_b"}, headers=a).status_code == 409
    assert client.post("/invitations/accept", json={"token": "guess-" + "x" * 38}, headers=outsider).status_code == 404
    token = client.post(f"/cases/{case_id}/invitations", json={"email": outsider["x-email"], "role": "reviewer"}, headers=a).json()["token"]
    assert session.scalar(select(Invitation).where(Invitation.token_hash == token)) is None      # stored hashed
    session.execute(update(Invitation).where(Invitation.email == outsider["x-email"]).values(expires_at=now() - timedelta(days=1)))
    session.commit()
    assert client.post("/invitations/accept", json={"token": token}, headers=outsider).status_code == 404
    assert client.get(f"/cases/{case_id}", headers=outsider).status_code == 404


def test_neutral_and_representative_roles_cannot_act_as_parties(client, ready_case, signup):
    case_id, a, _b, inv, _ = ready_case
    people = {}
    for role in ("reviewer", "mediator", "lawyer_a"):
        u = signup(role)
        t = client.post(f"/cases/{case_id}/invitations", json={"email": u["x-email"], "role": role}, headers=a).json()["token"]
        client.post("/invitations/accept", json={"token": t}, headers=u)
        client.post(f"/cases/{case_id}/consent", json={"process_case": True}, headers=u)
        people[role] = u
    up = lambda h: client.post(f"/cases/{case_id}/evidence", headers=h, data={"title": "t", "kind": "other"},
                               files={"file": ("f.txt", io.BytesIO(b"text about the contract"), "text/plain")}).status_code
    for neutral in ("reviewer", "mediator"):
        h = people[neutral]
        assert client.get(f"/cases/{case_id}", headers=h).status_code == 200                       # may read
        assert up(h) == 403
        assert client.post(f"/cases/{case_id}/submissions", json={"statement": "A neutral statement."}, headers=h).status_code == 403
        assert client.post(f"/cases/{case_id}/proceedings", json={}, headers=h).status_code == 403
        assert client.delete(f"/cases/{case_id}", headers=h).status_code == 403
        assert client.post(f"/cases/{case_id}/evidence/{inv}/stance", json={"stance": "disputed"}, headers=h).status_code == 403
        assert client.put(f"/cases/{case_id}/settlement-range", json={"amount": "1"}, headers=h).status_code == 403
    lawyer = people["lawyer_a"]
    assert up(lawyer) == 201                                                                         # acts for side A
    assert client.post(f"/cases/{case_id}/evidence/{inv}/stance", json={"stance": "disputed"}, headers=lawyer).status_code == 403
    assert client.delete(f"/cases/{case_id}", headers=lawyer).status_code == 403
    assert client.post(f"/cases/{case_id}/invitations", json={"email": "z@example.com", "role": "lawyer_a"}, headers=lawyer).status_code == 403
    s = client.post(f"/cases/{case_id}/settlements", headers=people["mediator"],
                    json={"kind": "partial_payment", "terms": "B pays half and A withdraws."}).json()
    assert s["approved_by_sides"] == []                                                              # a mediator's proposal approves nothing
    assert client.post(f"/cases/{case_id}/settlements/{s['id']}/decision", json={"approve": True}, headers=people["mediator"]).status_code == 403


def test_ids_from_another_case_do_not_cross_over(client, ready_case, signup):
    case_id, a, _b, inv, _ = ready_case
    m = signup("m")
    mine = client.post("/cases", json=FREELANCE, headers=m).json()["id"]
    client.post(f"/cases/{mine}/consent", json={"process_case": True}, headers=m)
    client.post(f"/cases/{mine}/submissions", json={"statement": "My own invoice under a contract is unpaid."}, headers=m)
    p = client.post(f"/cases/{mine}/proceedings", json={"skip_human": True, "mode": "express"}, headers=m).json()
    assert client.post(f"/proceedings/{p['id']}/what-if", json={"exclude_evidence_ids": [inv]}, headers=m).status_code == 422
    assert client.post(f"/cases/{mine}/evidence/{inv}/disclose", headers=m).status_code == 404
    assert client.post(f"/cases/{mine}/evidence/{inv}/stance", json={"stance": "admitted"}, headers=m).status_code == 404
    victim = client.post(f"/cases/{case_id}/proceedings", json={"skip_human": True, "mode": "express"}, headers=a).json()
    for path in ("", "/arguments", "/events", "/report", "/report/verify", "/replay"):
        assert client.get(f"/proceedings/{victim['id']}{path}", headers=m).status_code == 404, path


# ---- leakage ----------------------------------------------------------------------------------
def test_nothing_sensitive_reaches_logs_errors_or_the_model(client, ready_case, session, new_proceeding):
    case_id, a, b, *_ = ready_case
    llm = MockProvider()
    advance(session, new_proceeding(case_id), llm)
    prompts = json.dumps(llm.calls)
    for secret in (a["x-email"], b["x-email"], a["Authorization"].split()[1], "correct horse 42", a["x-id"]):
        assert secret not in prompts
    trail = json.dumps([e.data for e in session.scalars(select(AuditEvent))])
    assert "correct horse" not in trail and a["Authorization"].split()[1] not in trail and "INVOICE 17" not in trail
    err = client.post("/cases", headers={**a, "Content-Type": "application/json"}, content=b"{not json")
    assert err.status_code == 422 and "Traceback" not in err.text and "site-packages" not in err.text


def test_security_headers_and_cors(client):
    r = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers
    assert r.headers["x-frame-options"] == "DENY" and r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["cache-control"] == "no-store" and "frame-ancestors 'none'" in r.headers["content-security-policy"]
    ok = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_oversized_text_fields_are_refused(client, two_party_case):
    case_id, a, _ = two_party_case
    assert client.post(f"/cases/{case_id}/submissions", headers=a, json={"statement": "x" * 50_001}).status_code == 422
    assert client.post("/cases", headers=a, json={**FREELANCE, "summary": "y" * 20_001}).status_code == 422
    assert client.post("/legal/citations/verify", json={"text": "z" * 200_001}).status_code == 422
