"""Does the judge take the supported side when there is one, and abstain when there is not?

    NGJ_LLM_PROVIDER=ollama NGJ_LLM_MODEL=<model> uv run python benchmarks/judge_eval.py express J1-a-clear J2-b-clear ...

Each case in benchmarks/judge_cases/ was written so the supported direction is known. A run is
scored at case level:
  expected A or B      correct = some finding for that side and none for the other;
                       unnecessary abstention = no finding takes a side; wrong = a finding for the other side
  expected both        correct = "both partly supported", or findings for each side on different issues
  expected insufficient  correct = no finding takes a side; wrong = any finding for a side (over-reach)
Appends one row per run to benchmarks/results/judge_eval.jsonl. Nothing is tuned to these cases.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("NGJ_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp(prefix='ngj-judge-')}/j.db")
os.environ.setdefault("NGJ_MALWARE_SCAN", "false")
for p in ("packages", "apps/api", "apps/worker", "scripts", "benchmarks"):
    sys.path.insert(0, p)

import demo
from ablation import measure
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from ngj.debate_engine.models import Proceeding
from ngj.legal_engine.loader import load_packs
from ngj.orchestration.runner import advance
from ngj.precedent_engine.corpus import load_judgments
from ngj.shared.db import SessionLocal
from ngj_api.auth import _limit
from ngj_api.main import app

COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=False).stdout.strip()


def score(expected: str, states: list[str]) -> str:
    a, b, both = "a_better_supported" in states, "b_better_supported" in states, "both_partially_supported" in states
    if expected in ("A", "B"):
        mine, other = (a, b) if expected == "A" else (b, a)
        return "wrong_side" if other and not mine else "correct" if mine and not other else \
            "mixed" if mine and other else "partly" if both else "unnecessary_abstention"
    if expected == "both":
        return "correct" if both or (a and b) else "one_sided" if a or b else "unnecessary_abstention"
    return "over_reach" if a or b or both else "correct_abstention"


def main() -> None:
    mode, names = sys.argv[1], sys.argv[2:]
    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal() as s:
        load_packs(s)
        load_judgments(s)
    client = TestClient(app)
    out = Path("benchmarks/results/judge_eval.jsonl")
    for name in names:
        case = json.loads(next(p for d in ("judge_cases", "judge_cases_v2") if (p := Path(f"benchmarks/{d}/{name}.json")).exists()).read_text())
        _limit.hits.clear()
        cid, _ = demo.build(client, case)
        with SessionLocal() as s:
            p = Proceeding(case_id=cid, kind="trial", options={"skip_human": True, "mode": mode, **json.loads(os.environ.get("NGJ_EVAL_OPTIONS", "{}"))})
            s.add(p)
            s.commit()
            started = time.time()
            p = advance(s, p.id)
            m = measure(s, p, time.time() - started)
            findings = (p.state.get("assessment") or {}).get("findings", [])
            row = {"case": name, "expected": case["expected"]["direction"], "arm": mode,
                   "verdict": score(case["expected"]["direction"], [f["state"] for f in findings]) if p.status == "completed" else "run_failed",
                   "ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "commit": COMMIT,
                   # which arm of benchmarks/model_matrix.sh this is, and the model used for reading and structuring
                   "config": os.environ.get("NGJ_EVAL_CONFIG", ""), "fast_model": os.environ.get("NGJ_LLM_MODEL_FAST", ""),
                   "reasoning": os.environ.get("NGJ_LLM_DEEP_AGENTS", ""), **m,
                   "findings_detail": [{"issue": f["issue_id"], "state": f["state"], "evidence": f["evidence_ids"], "guards": f.get("guards", []),
                                        "reasoning": f["reasoning"][:400]} for f in findings]}
        with out.open("a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps({k: row[k] for k in ("case", "expected", "arm", "verdict", "status", "model", "wall_seconds", "model_calls",
                                              "tokens", "source_coverage", "states")}), flush=True)


if __name__ == "__main__":
    main()
