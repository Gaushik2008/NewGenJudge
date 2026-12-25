import os
import tempfile

# Tests get their own database and storage before any ngj module reads settings.
_tmp = tempfile.mkdtemp(prefix="ngj-test-")
os.environ.setdefault("NGJ_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["NGJ_STORAGE_DIR"] = f"{_tmp}/storage"
os.environ["NGJ_LLM_PROVIDER"] = "mock"
os.environ["NGJ_MALWARE_SCAN"] = "false"  # ClamAV takes ~15 s a file; exercised separately

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session", autouse=True)
def _schema():
    from alembic import command
    from alembic.config import Config

    command.upgrade(Config("alembic.ini"), "head")
    from ngj.legal_engine.loader import load_packs
    from ngj.shared.db import SessionLocal

    with SessionLocal() as s:
        load_packs(s)


@pytest.fixture
def client():
    from ngj_api.main import app

    return TestClient(app)


@pytest.fixture
def session():
    from ngj.shared.db import SessionLocal

    with SessionLocal() as s:
        yield s


@pytest.fixture(autouse=True)
def _no_rate_limit():
    from ngj_api.auth import _limit

    _limit.hits.clear()


@pytest.fixture
def signup(client):
    """signup('a') -> auth headers for a fresh user."""
    import uuid

    def make(name: str) -> dict:
        email = f"{name}-{uuid.uuid4().hex[:8]}@example.com"
        r = client.post("/auth/register", json={"email": email, "display_name": name, "password": "correct horse 42"})
        assert r.status_code == 201, r.text
        return {"Authorization": f"Bearer {r.json()['token']}", "x-email": email, "x-id": r.json()["user"]["id"]}

    return make


FREELANCE = {
    "title": "Unpaid freelance invoice",
    "summary": "I built a website under a written contract for Rs 50,000. The client accepted delivery "
               "but has not paid the final invoice of Rs 30,000.",
    "state": "Tamil Nadu", "dispute_date": "2026-03-01", "amount_claimed": "30000.00",
}


@pytest.fixture
def two_party_case(client, signup):
    """A case with both parties joined and consented: (case_id, headers_a, headers_b)."""
    a, b = signup("alice"), signup("bob")
    case = client.post("/cases", json=FREELANCE, headers=a).json()
    token = client.post(f"/cases/{case['id']}/invitations", json={"email": b["x-email"], "role": "party_b"},
                        headers=a).json()["token"]
    assert client.post("/invitations/accept", json={"token": token}, headers=b).status_code == 200
    for h in (a, b):
        client.post(f"/cases/{case['id']}/consent", json={"process_case": True}, headers=h)
    return case["id"], a, b
