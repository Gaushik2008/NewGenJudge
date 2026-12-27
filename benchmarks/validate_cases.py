"""Check that judge-case files can be filed through the real API (scope guard, evidence kinds, stances). No model is called.

    uv run python benchmarks/validate_cases.py benchmarks/judge_cases_v4/*.json
"""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["NGJ_DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp(prefix='ngj-validate-')}/v.db"
os.environ["NGJ_MALWARE_SCAN"] = "false"
os.environ["NGJ_LLM_PROVIDER"] = "mock"
for p in ("packages", "apps/api", "apps/worker", "scripts"):
    sys.path.insert(0, p)

import demo
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from ngj_api.auth import _limit
from ngj_api.main import app


def main() -> None:
    command.upgrade(Config("alembic.ini"), "head")
    client, bad = TestClient(app), 0
    for f in sys.argv[1:]:
        try:
            d = json.loads(Path(f).read_text())
            assert d["expected"]["direction"] in ("A", "B", "both", "insufficient") and d["expected"]["why"] and d["label"], "expected/label"
            assert all(e["stance"] in ("admitted", "disputed") and e["side"] in ("A", "B") for e in d["evidence"]), "stance/side"
            _limit.hits.clear()
            demo.build(client, d)
        except Exception as e:  # noqa: BLE001  any failure makes the file invalid; it is reported, not swallowed
            bad += 1
            print("INVALID", f, "|", type(e).__name__, str(e)[:200], "|", getattr(getattr(e, "response", None), "text", "")[:300])
    print(len(sys.argv) - 1 - bad, "valid,", bad, "invalid")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
