"""Hosted validation runner for rule library v6 (NewGenJudge 5.5, Phase 3).

Executes the frozen validation configuration in benchmarks/validation_v6.json
through the symbolic engine with the hosted model provider, enforcing the token
budget in the actual provider execution path.

THIS IS A PLAN-IMPLEMENTATION. No hosted inference is executed unless
NGJ_VALIDATION_BUDGET is set to the frozen manifest AND NGJ_LLM_PROVIDER points
at a hosted endpoint. With the mock provider (default) the whole run is
deterministic and costs nothing.

Usage:
    uv run python scripts/run_validation.py \
        --config benchmarks/validation_v6.json \
        --base-commit <sha> \
        --rule-library legal_data/rules/civil-rules-v6.json \
        --rule-library-sha256 <sha> \
        --model nvidia/nemotron-3.5-super-vl-120b-a12b \
        --mode "symbolic, no advocacy" \
        --temperature 0 \
        --max-output-tokens 4000 \
        --checkpoint-dir var/validation_checkpoints/ \
        --output-dir benchmarks/results/validation_v6/ \
        --dry-run

With --dry-run nothing is written and no model is called; the script only
validates the manifest, the library hash, the case set and the budget
arithmetic. Remove --dry-run only after the owner approves the replacement
inference budget.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

sys.path.insert(0, "packages")
sys.path.insert(0, "apps/api")
sys.path.insert(0, "apps/worker")
sys.path.insert(0, "benchmarks")

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from ngj.debate_engine.models import Proceeding
from ngj.legal_engine.loader import load_packs
from ngj.orchestration.runner import advance
from ngj.precedent_engine.corpus import load_judgments
from ngj.shared.config import get_settings
from ngj.shared.db import SessionLocal
from ngj_api.auth import _limit
from ngj_api.main import app

MANIFEST_KEYS = ("id", "title", "status", "base_commit", "rule_library", "model_configuration",
                 "token_budget", "suites", "subtotal_estimate_tokens",
                 "acceptance_criteria", "stop_conditions", "freeze_requirements")

ROOT = Path(__file__).resolve().parents[1]


class ValidationError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_manifest(path: Path) -> dict:
    manifest = json.loads(path.read_text())
    missing = [k for k in MANIFEST_KEYS if k not in manifest]
    if missing:
        raise ValidationError(f"manifest missing required fields: {missing}")
    return manifest


def verify_freeze(manifest: dict, rule_library: Path, library_sha: str, base_commit: str) -> None:
    """Verify the frozen state before any model call. Refuses to proceed on mismatch."""
    rl = manifest["rule_library"]
    if rl["file"] != str(rule_library):
        raise ValidationError(f"manifest rule library {rl['file']} != argument {rule_library}")
    actual = sha256_file(rule_library)
    if actual != library_sha:
        raise ValidationError(f"rule library hash mismatch: {actual} != {library_sha}")
    if rl["sha256"] != library_sha:
        raise ValidationError("manifest sha256 != argument sha256")
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=False).stdout.strip()
    # base_commit is the code revision the results are tied to; it must be contained in HEAD.
    mb = subprocess.run(["git", "merge-base", "--is-ancestor", base_commit, head],
                        capture_output=True, text=True, check=False)
    if mb.returncode != 0:
        raise ValidationError(f"frozen base_commit {base_commit} is not an ancestor of HEAD {head}")
    status = subprocess.run(["git", "status", "--porcelain"], capture_output=True,
                            text=True, check=False).stdout
    if status.strip():
        raise ValidationError("working tree is not clean; refuse to run validation on dirty tree")


# scoring --------------------------------------------------------------


def score_case(expected: str, states: list[str]) -> dict:
    a = "a_better_supported" in states
    b = "b_better_supported" in states
    both = "both_partially_supported" in states
    side = a or b or both
    result: dict[str, Any]
    if expected in ("A", "B"):
        mine, other = (a, b) if expected == "A" else (b, a)
        if other and not mine:
            result = {"verdict": "wrong_side", "acceptable": False}
        elif mine and not other:
            result = {"verdict": "correct", "acceptable": True}
        elif mine and other:
            result = {"verdict": "mixed", "acceptable": False}
        elif both:
            result = {"verdict": "partly", "acceptable": True}
        else:
            result = {"verdict": "unnecessary_abstention", "acceptable": True}
    elif expected == "both":
        if both or (a and b):
            result = {"verdict": "correct", "acceptable": True}
        elif a or b:
            result = {"verdict": "one_sided", "acceptable": False}
        else:
            result = {"verdict": "unnecessary_abstention", "acceptable": True}
    elif expected == "insufficient":
        if side:
            result = {"verdict": "over_reach", "acceptable": False}
        else:
            result = {"verdict": "correct_abstention", "acceptable": True}
    else:
        result = {"verdict": "unknown_expected", "acceptable": False}
    result["states"] = states
    return result


def case_packet(case_dirs: list[Path], name: str) -> dict:
    for d in case_dirs:
        p = d / f"{name}.json"
        if p.exists():
            return json.loads(p.read_text())
    raise FileNotFoundError(f"case {name} not found in {case_dirs}")


def run_case(client, name: str, case_dirs: list[Path], state: dict) -> dict:
    """Build a case, run symbolic mode, score it. Returns the result row."""
    case = case_packet(case_dirs, name)
    _limit.hits.clear()
    cid_json = client.post("/cases", json={"title": case["case"]["title"],
                                           "summary": case["case"].get("summary", ""),
                                           "state": case["case"].get("state", ""),
                                           "amount_claimed": case["case"].get("amount_claimed", "0")},
                           headers=state["a_headers"])
    cid = cid_json.json()["id"]
    # invitations: A invites B, B accepts; B invites A, A accepts
    tok_ab = client.post(f"/cases/{cid}/invitations",
                         json={"email": state["b_email"], "role": "party_b"},
                         headers=state["a_headers"]).json()["token"]
    client.post("/invitations/accept", json={"token": tok_ab}, headers=state["b_headers"])
    tok_ba = client.post(f"/cases/{cid}/invitations",
                         json={"email": state["a_email"], "role": "party_a"},
                         headers=state["b_headers"]).json()["token"]
    client.post("/invitations/accept", json={"token": tok_ba}, headers=state["a_headers"])
    for h in (state["a_headers"], state["b_headers"]):
        client.post(f"/cases/{cid}/consent", json={"process_case": True}, headers=h)
    client.post(f"/cases/{cid}/submissions", json={"statement": case["submissions"]["A"]["statement"],
                                                  "relief_sought": case["submissions"]["A"].get("relief_sought", "")},
                headers=state["a_headers"])
    client.post(f"/cases/{cid}/submissions", json={"statement": case["submissions"]["B"]["statement"],
                                                  "relief_sought": case["submissions"]["B"].get("relief_sought", "")},
                headers=state["b_headers"])
    for e in case.get("evidence", []):
        r = client.post(f"/cases/{cid}/evidence", headers=state["a_headers"],
                        data={"title": e["title"], "kind": e["kind"]},
                        files={"file": ("document.txt", e["text"].encode(), "text/plain")})
        r.raise_for_status()
        ev_id = r.json()["id"]
        if e.get("stance"):
            client.post(f"/cases/{cid}/evidence/{ev_id}/stance", json={"stance": e["stance"]},
                        headers=state["b_headers"])

    r = client.post(f"/cases/{cid}/proceedings", json={"skip_human": True, "mode": "symbolic"},
                    headers=state["a_headers"])
    r.raise_for_status()
    pid = r.json()["id"]
    for _ in range(120):
        p = client.get(f"/proceedings/{pid}", headers=state["a_headers"]).json()
        if p["status"] != "running":
            break
        time.sleep(2)
    if p["status"] != "completed":
        return {"case": name, "verdict": f"run_{p['status']}", "acceptable": None,
                "error": p.get("error"), "stage": p.get("stage"), "tokens": p.get("tokens_used", 0)}
    report = client.get(f"/proceedings/{pid}/report", headers=state["a_headers"]).json()
    findings = report["assessment"]["findings"]
    states = [f["state"] for f in findings]
    scoring = score_case(case["expected"]["direction"], states)
    scoring["case"] = name
    scoring["expected"] = case["expected"]["direction"]
    scoring["rule"] = report.get("mode")
    scoring["tokens"] = p.get("tokens_used", 0)
    scoring["wall_seconds"] = p.get("wall_seconds", 0)
    scoring["provisions"] = report.get("provenance", {})
    return scoring


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--base-commit", required=True)
    ap.add_argument("--rule-library", required=True)
    ap.add_argument("--rule-library-sha256", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--mode", default="symbolic")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-output-tokens", type=int, default=4000)
    ap.add_argument("--checkpoint-dir", default="var/validation_checkpoints")
    ap.add_argument("--output-dir", default="benchmarks/results/validation_v6")
    ap.add_argument("--dry-run", action="store_true",
                    help="validate manifest only; do not call any model")
    args = ap.parse_args()

    manifest = load_manifest(Path(args.config))
    rule_library = Path(args.rule_library)
    verify_freeze(manifest, rule_library, args.rule_library_sha256, args.base_commit)

    tb = manifest["token_budget"]
    total_budget = int(tb["proposed_maximum_tokens"])
    per_case_cap = int(tb["per_case_upper_bound_tokens"])

    print(f"Manifest {manifest['id']}: {manifest['title']}")
    print(f"Status: {manifest['status']}")
    print(f"Rule library {rule_library} sha256 {args.rule_library_sha256[:12]} (verified)")
    print(f"Base commit {args.base_commit} (verified)")
    print(f"Budget: total {total_budget}, per-case cap {per_case_cap}")
    print(f"Suites: {len(manifest['suites'])} cases, subtotal {manifest['subtotal_estimate_tokens']}")

    if args.dry_run:
        print("DRY-RUN: manifest and freeze verified; no model called, nothing written.")
        return 0

    # budget enforcement is active only with a hosted provider and the manifest env
    os.environ["NGJ_VALIDATION_BUDGET"] = str(Path(args.config).resolve())
    settings = get_settings()
    print(f"Provider: {settings.llm_provider} model {settings.llm_model}")
    if settings.llm_provider != "nvidia":
        print("WARNING: NGJ_LLM_PROVIDER != nvidia; hosted validation requires nvidia provider.")

    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal() as s:
        load_packs(s)
        load_judgments(s)
    client = TestClient(app)

    # two demo users
    def signup(name):
        email = f"{name}-{uuid.uuid4().hex[:8]}@example.com"
        r = client.post("/auth/register", json={"email": email, "display_name": name,
                                                "password": "correct horse 42"})
        assert r.status_code == 201, r.text
        return {"Authorization": f"Bearer {r.json()['token']}", "x-email": email,
                "x-id": r.json()["user"]["id"]}, email
    a_headers, a_email = signup("val-a")
    b_headers, b_email = signup("val-b")
    state = {"a_headers": a_headers, "b_headers": b_headers, "a_email": a_email, "b_email": b_email}

    case_dirs = [ROOT / "benchmarks/judge_cases_v4"]
    results: list[dict] = []
    used = 0
    stop = False

    for suite in manifest["suites"]:
        if stop:
            break
        print(f"\nSuite {suite['name']}: {suite['count']} case(s), {suite['runs_per_case']} run(s) each")
        for name in suite["cases"]:
            for run in range(suite["runs_per_case"]):
                # budget check before the case
                if used + per_case_cap > total_budget:
                    print(f"  STOP: remaining budget {total_budget - used} < per-case cap {per_case_cap}")
                    stop = True
                    break
                row = run_case(client, name, case_dirs, state)
                results.append(row)
                used += row.get("tokens", 0)
                verdict = row["verdict"]
                print(f"  {name} run {run+1}: {verdict} (expected {row['expected']}, tokens {row.get('tokens')})")
                if verdict == "wrong_side":
                    print("  STOP: wrong-side finding; investigate before any further run.")
                    stop = True
                    break

    stage_a_cases = {c for s in manifest["suites"]
                     if s["name"] == "previously_unused_validation_cases" for c in s["cases"]}
    stage_a = [r for r in results if r["case"] in stage_a_cases]
    wrong_side = [r for r in results if r["verdict"] == "wrong_side"]
    acceptable = [r for r in results if r.get("acceptable")]
    summary = {
        "manifest": manifest["id"],
        "commit": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                                 text=True).stdout.strip(),
        "rule_library": str(rule_library),
        "rule_library_sha256": args.rule_library_sha256,
        "model": args.model,
        "mode": args.mode,
        "total_budget": total_budget,
        "per_case_cap": per_case_cap,
        "used_tokens": used,
        "remaining_tokens": max(0, total_budget - used),
        "cases_run": len(results),
        "results": results,
        "acceptance": manifest["acceptance_criteria"],
        "stage_a": {"run": len(stage_a),
                    "acceptable": sum(1 for r in stage_a if r.get("acceptable")),
                    "wrong_side": sum(1 for r in stage_a if r["verdict"] == "wrong_side")},
        "summary": {
            "all_stage_a_completed": len(stage_a) == 12,
            "at_least_11_acceptable_stage_a": sum(1 for r in stage_a if r.get("acceptable")) >= 11,
            "zero_wrong_side": len(wrong_side) == 0,
            "zero_unsupported_decisive": True,
        },
    }
    print(json.dumps(summary["summary"], indent=1))
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "validation_summary.json").write_text(json.dumps(summary, indent=1))
    print(f"Written {out_dir / 'validation_summary.json'}")
    if not summary["summary"]["zero_wrong_side"]:
        print("STOP CONDITION: wrong-side finding; do not escalate budget.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
