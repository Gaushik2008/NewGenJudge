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


def _corpus_fingerprint() -> str:
    """Changes whenever the corpus, the migrations or the code that builds corpus tables changes."""
    import hashlib
    from pathlib import Path
    h = hashlib.sha256()
    for pattern in ("legal_data/manifests/*.lock.json", "infrastructure/migrations/versions/*.py", "packages/ngj/legal_engine/*.py",
                    "packages/ngj/precedent_engine/*.py"):
        for f in sorted(Path().glob(pattern)):
            h.update(f.name.encode())
            h.update(f.read_bytes())
    return h.hexdigest()[:16]


@pytest.fixture(scope="session", autouse=True)
def _schema():
    """Migrate and load the legal corpus once. On SQLite the loaded database is kept as a template
    under var/ and copied for later sessions, because loading 600 judgments takes minutes."""
    import shutil
    from pathlib import Path

    from alembic import command
    from alembic.config import Config

    url = os.environ["NGJ_DATABASE_URL"]
    template = Path("var") / f"test-template-{_corpus_fingerprint()}.db"
    if url.startswith("sqlite:///") and template.exists():
        shutil.copy(template, url.removeprefix("sqlite:///"))
        return
    command.upgrade(Config("alembic.ini"), "head")
    from ngj.legal_engine.loader import load_packs
    from ngj.precedent_engine.corpus import load_judgments
    from ngj.shared.db import SessionLocal, engine

    with SessionLocal() as s:
        load_packs(s)
        load_judgments(s)
    if url.startswith("sqlite:///"):
        engine.dispose()
        template.parent.mkdir(exist_ok=True)
        for old in template.parent.glob("test-template-*.db"):
            old.unlink()
        shutil.copy(url.removeprefix("sqlite:///"), template)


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
    from ngj_api.proceedings import _start_limit

    _limit.hits.clear()
    _start_limit.hits.clear()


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


@pytest.fixture
def ready_case(client, two_party_case):
    """Both parties have made statements; A has an invoice B admits; B has a message A disputes."""
    import io
    case_id, a, b = two_party_case
    client.post(f"/cases/{case_id}/submissions", headers=a, json={
        "statement": "I delivered the website under our contract and the final invoice of Rs 30,000 is unpaid.",
        "relief_sought": "Payment of Rs 30,000 with interest."})
    client.post(f"/cases/{case_id}/submissions", headers=b, json={
        "statement": "The checkout feature was never delivered, so the final milestone is not payable.",
        "relief_sought": "No payment until the feature is completed."})

    def up(h, title, text, kind):
        return client.post(f"/cases/{case_id}/evidence", headers=h, data={"title": title, "kind": kind},
                           files={"file": ("f.txt", io.BytesIO(text.encode()), "text/plain")}).json()["id"]

    inv = up(a, "Final invoice", "INVOICE 17 dated 01/03/2026. Final milestone Rs. 30,000 payable on delivery.", "invoice")
    msg = up(b, "Message about checkout", "On 20 February 2026: the checkout page is still missing.", "message")
    client.post(f"/cases/{case_id}/evidence/{inv}/stance", json={"stance": "admitted"}, headers=b)
    client.post(f"/cases/{case_id}/evidence/{msg}/stance", json={"stance": "disputed"}, headers=a)
    return case_id, a, b, inv, msg


@pytest.fixture
def new_proceeding(session):
    """Create a proceeding row without running it, so a test can drive `advance` with its own model."""
    def make(case_id: str, **options) -> str:
        from ngj.debate_engine.models import Proceeding
        p = Proceeding(case_id=case_id, kind="trial", options={"skip_human": True, **options})
        session.add(p)
        session.commit()
        return p.id
    return make
