import os
import tempfile

# Tests get their own database and storage before any ngj module reads settings.
_tmp = tempfile.mkdtemp(prefix="ngj-test-")
os.environ.setdefault("NGJ_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["NGJ_STORAGE_DIR"] = f"{_tmp}/storage"
os.environ["NGJ_LLM_PROVIDER"] = "mock"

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
