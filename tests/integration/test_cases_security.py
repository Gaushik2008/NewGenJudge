import pytest
from sqlalchemy import update

from ngj.cases.models import AuditEvent
from ngj.security import audit, scope_guard
from tests.conftest import FREELANCE

# ---- CivilScopeGuard -------------------------------------------------------------------------
CRIMINAL = [
    "An FIR was registered against my neighbour for theft and I want him arrested.",
    "Please assess my bail application; I am accused under Section 420 IPC.",
    "The police filed a chargesheet for assault. What sentence will the accused get?",
    "I want to quash the FIR filed against me under the Bharatiya Nyaya Sanhita.",
    "My brother was murdered and the trial is pending in the sessions court.",
    "He stole my motorcycle and threatened to kill me.",
    "Cheque bounce case under Section 138 of the Negotiable Instruments Act; summons issued to the accused.",
    "Anticipatory bail in a dowry harassment case.",
]
MIXED = [
    "The contractor breached our construction agreement and also forged my signature on the completion certificate.",
    "My landlord refuses to return the security deposit and I have filed a police complaint for cheating.",
    "The seller sold a defective product, refused the refund, and I lodged an FIR against the shop.",
]
CIVIL = [
    ("The client accepted the website but did not pay the final invoice under our contract.", "money_recovery"),
    ("I bought a washing machine that was defective; the seller refuses a refund despite the warranty.", "consumer"),
    ("My landlord has kept the security deposit after I vacated the flat.", "rental"),
    ("The supplier delivered late in breach of the purchase order and agreement.", "contract"),
]


@pytest.mark.parametrize("text", CRIMINAL)
def test_criminal_matters_are_rejected(text):
    d = scope_guard.classify(text)
    assert d.status == "criminal_rejected" and not d.may_proceed


@pytest.mark.parametrize("text", MIXED)
def test_mixed_matters_are_held_for_review(text):
    d = scope_guard.classify(text)
    assert d.status == "mixed_requires_review" and not d.may_proceed


@pytest.mark.parametrize("text,category", CIVIL)
def test_supported_civil_matters_pass(text, category):
    d = scope_guard.classify(text)
    assert d.status == "supported_civil" and d.category == category


def test_unrecognised_matter_is_not_silently_supported():
    d = scope_guard.classify("I have a problem with someone and I want justice quickly please help.")
    assert d.status == "unclear" and not d.may_proceed


def test_criminal_case_cannot_be_created(client, signup):
    a = signup("a")
    r = client.post("/cases", json={"title": "Bail", "summary": CRIMINAL[1] + " Please help urgently."}, headers=a)
    assert r.status_code == 422 and r.json()["detail"]["scope_status"] == "criminal_rejected"
    assert client.get("/cases", headers=a).json() == []


def test_criminal_turn_in_a_submission_halts_the_case(client, two_party_case):
    case_id, a, _ = two_party_case
    r = client.post(f"/cases/{case_id}/submissions", headers=a,
                    json={"statement": "He also forged my signature on the invoice and I filed an FIR."})
    assert r.status_code == 422
    assert client.get(f"/cases/{case_id}", headers=a).json()["status"] == "halted_scope_review"


# ---- Accounts --------------------------------------------------------------------------------
def test_auth_basics(client, signup):
    a = signup("a")
    assert client.get("/auth/me", headers=a).json()["email"] == a["x-email"]
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer nonsense"}).status_code == 401
    assert client.post("/auth/login", json={"email": a["x-email"], "password": "wrong password!"}).status_code == 401
    assert client.post("/auth/register", json={"email": a["x-email"], "display_name": "x",
                                               "password": "short"}).status_code == 422
    client.post("/auth/logout", headers=a)
    assert client.get("/auth/me", headers=a).status_code == 401


def test_login_is_rate_limited(client):
    codes = [client.post("/auth/login", json={"email": "nobody@example.com", "password": "x" * 12}).status_code
             for _ in range(12)]
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]


def test_deleted_account_cannot_sign_in(client, signup):
    a = signup("a")
    assert client.delete("/auth/me", headers=a).status_code == 204
    assert client.get("/auth/me", headers=a).status_code == 401
    assert client.post("/auth/login", json={"email": a["x-email"], "password": "correct horse 42"}).status_code == 401


# ---- Cross-user access (horizontal and vertical) ---------------------------------------------
def test_outsider_cannot_reach_any_case_resource(client, two_party_case, signup):
    case_id, a, _ = two_party_case
    client.post(f"/cases/{case_id}/submissions", json={"statement": "The invoice is unpaid since March."}, headers=a)
    mallory = signup("mallory")
    for method, path, body in [
        ("get", f"/cases/{case_id}", None), ("get", f"/cases/{case_id}/submissions", None),
        ("get", f"/cases/{case_id}/audit", None), ("delete", f"/cases/{case_id}", None),
        ("post", f"/cases/{case_id}/consent", {"process_case": True}),
        ("post", f"/cases/{case_id}/submissions", {"statement": "I am not on this case at all."}),
        ("post", f"/cases/{case_id}/invitations", {"email": "x@example.com", "role": "mediator"}),
        ("delete", f"/cases/{case_id}/members/{a['x-id']}", None),
    ]:
        r = client.request(method, path, json=body, headers=mallory)
        assert r.status_code == 404, (method, path, r.status_code)
        assert client.request(method, path, json=body).status_code == 401
    assert client.get("/cases", headers=mallory).json() == []


def test_invitation_is_bound_to_the_invited_email(client, signup):
    a, b, mallory = signup("a"), signup("b"), signup("m")
    case = client.post("/cases", json=FREELANCE, headers=a).json()
    token = client.post(f"/cases/{case['id']}/invitations", json={"email": b["x-email"], "role": "party_b"},
                        headers=a).json()["token"]
    assert client.post("/invitations/accept", json={"token": token}, headers=mallory).status_code == 404
    assert client.post("/invitations/accept", json={"token": token}, headers=b).status_code == 200
    assert client.post("/invitations/accept", json={"token": token}, headers=b).status_code == 404  # single use


def test_confidential_submission_stays_on_its_side(client, two_party_case):
    case_id, a, b = two_party_case
    client.post(f"/cases/{case_id}/submissions", headers=a,
                json={"statement": "Private note: I would settle for Rs 20,000.", "confidential": True})
    client.post(f"/cases/{case_id}/submissions", headers=a, json={"statement": "The final invoice is unpaid."})
    assert len(client.get(f"/cases/{case_id}/submissions", headers=a).json()) == 2
    seen_by_b = client.get(f"/cases/{case_id}/submissions", headers=b).json()
    assert [s["statement"] for s in seen_by_b] == ["The final invoice is unpaid."]


def test_roles_cannot_exceed_their_side(client, two_party_case, signup):
    case_id, a, b = two_party_case
    # B cannot plant a lawyer on A's side; a neutral mediator cannot invite or submit.
    assert client.post(f"/cases/{case_id}/invitations", json={"email": "x@example.com", "role": "lawyer_a"},
                       headers=b).status_code == 403
    med = signup("med")
    token = client.post(f"/cases/{case_id}/invitations", json={"email": med["x-email"], "role": "mediator"},
                        headers=a).json()["token"]
    client.post("/invitations/accept", json={"token": token}, headers=med)
    client.post(f"/cases/{case_id}/consent", json={"process_case": True}, headers=med)
    assert client.post(f"/cases/{case_id}/submissions", json={"statement": "A mediator statement here."},
                       headers=med).status_code == 403
    assert client.post(f"/cases/{case_id}/invitations", json={"email": "y@example.com", "role": "reviewer"},
                       headers=med).status_code == 403
    # B cannot remove Party A.
    assert client.delete(f"/cases/{case_id}/members/{a['x-id']}", headers=b).status_code == 403


def test_access_revocation_takes_effect_immediately(client, two_party_case, signup):
    case_id, a, _ = two_party_case
    lawyer = signup("lawyer")
    token = client.post(f"/cases/{case_id}/invitations", json={"email": lawyer["x-email"], "role": "lawyer_a"},
                        headers=a).json()["token"]
    client.post("/invitations/accept", json={"token": token}, headers=lawyer)
    assert client.get(f"/cases/{case_id}", headers=lawyer).status_code == 200
    assert client.delete(f"/cases/{case_id}/members/{lawyer['x-id']}", headers=a).status_code == 204
    assert client.get(f"/cases/{case_id}", headers=lawyer).status_code == 404


def test_consent_is_required_before_submitting(client, signup):
    a = signup("a")
    case = client.post("/cases", json=FREELANCE, headers=a).json()
    assert case["one_sided"] is True
    r = client.post(f"/cases/{case['id']}/submissions", json={"statement": "The invoice is unpaid."}, headers=a)
    assert r.status_code == 409


def test_case_deletion_needs_both_parties(client, two_party_case):
    case_id, a, b = two_party_case
    assert client.delete(f"/cases/{case_id}", headers=a).json() == {"deleted": False, "waiting_for_other_party": True}
    assert client.delete(f"/cases/{case_id}", headers=b).json() == {"deleted": True}
    assert client.get(f"/cases/{case_id}", headers=a).status_code == 404


# ---- Audit trail -----------------------------------------------------------------------------
def test_audit_chain_detects_tampering(client, two_party_case, session):
    case_id, a, _ = two_party_case
    types = [e["type"] for e in client.get(f"/cases/{case_id}/audit", headers=a).json()]
    assert types[:3] == ["case.created", "case.invitation_created", "case.member_joined"]
    assert audit.verify_chain(session) is None
    victim = session.query(AuditEvent).filter_by(case_id=case_id).first()
    session.execute(update(AuditEvent).where(AuditEvent.id == victim.id).values(type="case.something_else"))
    session.commit()
    assert audit.verify_chain(session) == victim.id
    session.execute(update(AuditEvent).where(AuditEvent.id == victim.id).values(type="case.created"))
    session.commit()
    assert audit.verify_chain(session) is None
