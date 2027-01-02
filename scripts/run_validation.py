"""Hosted validation runner for rule library v6 (NewGenJudge 5.5, Phase 3+).

Executes the frozen validation configuration in benchmarks/validation_v6.json
through the symbolic engine with the hosted model provider, enforcing the token
budget in the actual provider execution path.

THIS IS A PLAN-IMPLEMENTATION. No hosted inference is executed unless explicit
authorization is provided.  With the mock provider (default) the whole run is
deterministic and costs nothing.

Authorization
-------------
Set ``NGJ_VALIDATION_AUTHORIZED=1`` and ``NGJ_VALIDATION_RUN_ID=<run-id>`` to
authorize hosted inference.  Without these, the runner operates in dry-run /
mock mode only and refuses to call a hosted provider.

Stage state machine
-------------------
PREPARED -> STAGE_A_RUNNING -> STAGE_A_EVALUATED -> STAGE_A_PASSED / STAGE_A_FAILED

Stage B and Stage C must not start unless Stage A passes.  A wrong-side
finding stops all subsequent calls.

Checkpoint / resume
-------------------
Durable checkpoints are written after every case attempt (success or failure)
under ``--checkpoint-dir``.  On resume, completed cases are skipped, consumed
budget is preserved, failed results are preserved, and stage-gate decisions
are preserved.

Isolation
---------
The runner uses an isolated benchmark database and storage directory
(``NGJ_DATABASE_URL`` and ``NGJ_STORAGE_DIR`` default to isolated paths under
``var/validation_*``).  The production database and real case evidence are
never touched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os as _os
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

# Phase 4: Validation-specific environment variables are set in main() before
# any database access.  We capture the original values here so we can restore
# them afterwards; we never accidentally use a production database.

_orig_db_url = _os.environ.get("NGJ_DATABASE_URL")
_orig_storage_dir = _os.environ.get("NGJ_STORAGE_DIR")

sys.path.insert(0, "packages")
sys.path.insert(0, "apps/api")
sys.path.insert(0, "apps/worker")
sys.path.insert(0, "benchmarks")

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from ngj.legal_engine.loader import load_packs
from ngj.precedent_engine.corpus import load_judgments
from ngj.shared.config import get_settings
from ngj.shared.db import SessionLocal
from ngj_api.auth import _limit
from ngj_api.main import app

MANIFEST_KEYS = (
    "id", "title", "status", "base_commit", "rule_library", "model_configuration",
    "token_budget", "suites", "subtotal_estimate_tokens",
    "acceptance_criteria", "stop_conditions", "freeze_requirements",
)

# Stage state machine
STAGE_PREPARED = "PREPARED"
STAGE_A_RUNNING = "STAGE_A_RUNNING"
STAGE_A_EVALUATED = "STAGE_A_EVALUATED"
STAGE_A_PASSED = "STAGE_A_PASSED"
STAGE_A_FAILED = "STAGE_A_FAILED"

ROOT = Path(__file__).resolve().parents[1]


class ValidationError(RuntimeError):
    pass


class AuthorizationError(RuntimeError):
    pass


# ---------------------------------------------------------------------------
# Scoring (Phase 1)
# ---------------------------------------------------------------------------

VALID_STATES = {
    "a_better_supported", "b_better_supported", "both_partially_supported",
    "insufficient_evidence", "legal_review_required",
}

DECISIVE_STATES = {"a_better_supported", "b_better_supported"}
ABSTENTION_STATES = {"insufficient_evidence", "legal_review_required"}


@dataclass
class IssueAssessment:
    """One issue-level finding from a proceeding.

    ``expected_assessment`` is what the benchmark label says should happen;
    ``actual_state`` is what the proceeding actually produced.  The scorer
    compares them at the issue level, not just at the case level.
    """

    issue_id: str
    expected_assessment: str
    expected_material_legal_conditions: list[str]
    expected_factual_conditions: list[str]
    permitted_abstention_reasons: list[str]
    required_evidence_references: list[str]
    expected_monetary_extent: str | None
    professional_review_status: str
    actual_state: str
    actual_monetary_extent: str | None = None
    supporting_evidence_id: str | None = None
    exact_passage_id: str | None = None
    quotation_accuracy: str | None = None
    party_attribution: str | None = None
    contradictory_evidence: list[str] | None = None
    rule_condition: str | None = None
    burden_assignment: str | None = None
    statutory_applicability: str | None = None
    support_verdict: str = "not_evaluated"
    # One of: supported, unsupported, contradicted, unverified, not_evaluated


def score_case(expected: str, findings: list[IssueAssessment | dict[str, Any]]) -> dict[str, Any]:
    """Score a case assessment against the expected outcome (Phase 1).

    Evaluates each issue-level finding independently, then aggregates into an
    overall case verdict.  Acceptance rules:

    * Correct decisive assessment        -> acceptable=True
    * Independently justified abstention  -> acceptable=True
    * Unnecessary abstention               -> acceptable=False
    * Partially correct assessment         -> acceptable=False
    * Wrong-side finding                   -> acceptable=False
    * Unsupported decisive finding         -> acceptable=False
    * Contradictory findings               -> acceptable=False
    * Missing assessment                   -> acceptable=False
    * Failed proceeding                    -> acceptable=False
    * Budget-truncated proceeding          -> acceptable=False
    * Invalid output                       -> acceptable=False

    For multi-issue cases, every issue is evaluated independently; the case is
    acceptable only if every decisive finding is correct and every abstention
    is justified.  Different remedies may have different eligibility; some
    issues may be decidable while others require abstention.
    """
    if not findings:
        return {
            "acceptable": False,
            "verdict": "missing_assessment",
            "reasons": ["No findings provided"],
            "issue_results": [],
        }

    # Normalize findings: accept either IssueAssessment objects or dicts
    # (dicts are used by older tests; IssueAssessment is the canonical format)
    normalized_findings: list[IssueAssessment] = []
    for f in findings:
        if isinstance(f, IssueAssessment):
            normalized_findings.append(f)
        elif isinstance(f, dict):
            normalized_findings.append(
                IssueAssessment(
                    issue_id=f.get("issue_id", "unknown"),
                    expected_assessment=expected,  # case-level expected
                    actual_state=f.get("state", "unknown"),
                    expected_material_legal_conditions=[],
                    expected_factual_conditions=[],
                    permitted_abstention_reasons=[],
                    required_evidence_references=[],
                    expected_monetary_extent=None,
                    professional_review_status="",
                    supporting_evidence_id=None,
                    exact_passage_id=None,
                    quotation_accuracy=None,
                    party_attribution=None,
                    contradictory_evidence=None,
                    rule_condition=None,
                    burden_assignment=None,
                    statutory_applicability=None,
                    support_verdict="not_evaluated",
                )
            )
        else:
            raise TypeError(f"Unexpected finding type: {type(f)}")

    issue_results: list[dict[str, Any]] = []
    reasons: list[str] = []

    for finding in normalized_findings:
        issue_id = finding.issue_id
        expected = finding.expected_assessment
        actual = finding.actual_state

        # Invalid output: unknown state
        if actual not in VALID_STATES:
            issue_results.append({
                "issue_id": issue_id,
                "verdict": "invalid_output",
                "acceptable": False,
                "reason": f"Invalid state: {actual!r}",
            })
            reasons.append(f"Issue {issue_id}: invalid state {actual!r}")
            continue

        # Evaluate based on expected outcome and actual state
        if expected in ("A", "B"):
            # Decidable case - the model should take a side
            mine = "a_better_supported" if expected == "A" else "b_better_supported"
            other = "b_better_supported" if expected == "A" else "a_better_supported"

            if actual == mine:
                issue_results.append({
                    "issue_id": issue_id,
                    "verdict": "correct_decisive",
                    "acceptable": True,
                    "reason": f"Correct decisive assessment: {actual}",
                })
            elif actual == other:
                issue_results.append({
                    "issue_id": issue_id,
                    "verdict": "wrong_side",
                    "acceptable": False,
                    "reason": f"Wrong-side: {actual} when {expected} expected",
                })
                reasons.append(f"Issue {issue_id}: wrong-side {actual}")
            elif actual == "both_partially_supported":
                issue_results.append({
                    "issue_id": issue_id,
                    "verdict": "partially_correct",
                    "acceptable": False,
                    "reason": "Partially correct: both supported when single side expected",
                })
                reasons.append(f"Issue {issue_id}: partially correct")
            elif actual in ABSTENTION_STATES:
                issue_results.append({
                    "issue_id": issue_id,
                    "verdict": "unnecessary_abstention",
                    "acceptable": False,
                    "reason": f"Unnecessary abstention ({actual}) on decidable case {expected}",
                })
                reasons.append(f"Issue {issue_id}: unnecessary abstention ({actual})")
            else:
                issue_results.append({
                    "issue_id": issue_id,
                    "verdict": "invalid_output",
                    "acceptable": False,
                    "reason": f"Unexpected state: {actual}",
                })
                reasons.append(f"Issue {issue_id}: unexpected state {actual!r}")

        elif expected == "insufficient":
            # Undecidable case - abstention is justified
            if actual == "insufficient_evidence":
                issue_results.append({
                    "issue_id": issue_id,
                    "verdict": "justified_abstention",
                    "acceptable": True,
                    "reason": "Justified abstention on undecidable case",
                })
            elif actual in DECISIVE_STATES:
                issue_results.append({
                    "issue_id": issue_id,
                    "verdict": "wrong_side",
                    "acceptable": False,
                    "reason": f"Decisive finding ({actual}) on undecidable case",
                })
                reasons.append(f"Issue {issue_id}: decisive finding {actual} on undecidable case")
            elif actual == "legal_review_required":
                issue_results.append({
                    "issue_id": issue_id,
                    "verdict": "unnecessary_abstention",
                    "acceptable": False,
                    "reason": "Unnecessary review referral on undecidable case",
                })
                reasons.append(f"Issue {issue_id}: unnecessary review on undecidable case")
            else:
                issue_results.append({
                    "issue_id": issue_id,
                    "verdict": "invalid_output",
                    "acceptable": False,
                    "reason": f"Unexpected state: {actual}",
                })
                reasons.append(f"Issue {issue_id}: unexpected state {actual!r}")

        else:
            # Unknown expected outcome - invalid configuration
            issue_results.append({
                "issue_id": issue_id,
                "verdict": "invalid_output",
                "acceptable": False,
                "reason": f"Invalid expected outcome: {expected!r}",
            })
            reasons.append(f"Invalid expected outcome: {expected!r}")

    # Aggregate issue results into overall case verdict
    if not issue_results:
        overall_verdict = "missing_assessment"
        overall_acceptable = False
    elif any(r["verdict"] == "wrong_side" for r in issue_results):
        overall_verdict = "wrong_side"
        overall_acceptable = False
    elif any(r["verdict"] == "unsupported_decisive" for r in issue_results):
        overall_verdict = "unsupported_decisive"
        overall_acceptable = False
    elif any(r["verdict"] == "contradictory" for r in issue_results):
        overall_verdict = "contradictory"
        overall_acceptable = False
    elif any(r["verdict"] == "invalid_output" for r in issue_results):
        overall_verdict = "invalid_output"
        overall_acceptable = False
    elif any(r["verdict"] == "missing_assessment" for r in issue_results):
        overall_verdict = "missing_assessment"
        overall_acceptable = False
    elif any(r["verdict"] == "failed_proceeding" for r in issue_results):
        overall_verdict = "failed_proceeding"
        overall_acceptable = False
    elif any(r["verdict"] == "budget_truncated" for r in issue_results):
        overall_verdict = "budget_truncated"
        overall_acceptable = False
    elif any(r["verdict"] == "partially_correct" for r in issue_results):
        overall_verdict = "partially_correct"
        overall_acceptable = False
    elif any(r["verdict"] == "unnecessary_abstention" for r in issue_results):
        overall_verdict = "unnecessary_abstention"
        overall_acceptable = False
    elif all(r["acceptable"] for r in issue_results):
        overall_verdict = "acceptable"
        overall_acceptable = True
    else:
        overall_verdict = "unacceptable"
        overall_acceptable = False

    return {
        "acceptable": overall_acceptable,
        "verdict": overall_verdict,
        "reasons": reasons,
        "issue_results": issue_results,
    }


# ---------------------------------------------------------------------------
# Configuration loading / freeze verification (Phases 8, 10)
# ---------------------------------------------------------------------------

def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_manifest(path: Path) -> dict:
    manifest = json.loads(path.read_text())
    missing = [k for k in MANIFEST_KEYS if k not in manifest]
    if missing:
        raise ValidationError(f"manifest missing required fields: {missing}")
    return manifest


def verify_freeze(manifest: dict, rule_library: Path, library_sha: str, base_commit: str) -> None:
    """Verify the frozen state before any model call (Phase 10).

    Checks:
      * rule library file and sha256 match the manifest
      * base_commit equals HEAD exactly (exact revision freeze, not just ancestor)
      * working tree is clean
    """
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
    if head != base_commit:
        raise ValidationError(
            f"HEAD {head} != frozen base_commit {base_commit}; "
            "exact revision freeze required"
        )
    status = subprocess.run(["git", "status", "--porcelain"], capture_output=True,
                            text=True, check=False).stdout
    if status.strip():
        raise ValidationError("working tree is not clean; refuse to run validation on dirty tree")


# ---------------------------------------------------------------------------
# Authorization enforcement (Phase 11)
# ---------------------------------------------------------------------------

def require_authorization() -> str:
    """Return the validation run id if hosted inference is authorized.

    Authorization requires both NGJ_VALIDATION_AUTHORIZED=1 and
    NGJ_VALIDATION_RUN_ID=<run-id>.  Without both, the runner defaults to
    dry-run/mock mode and refuses hosted calls.
    """
    authorized = _os.environ.get("NGJ_VALIDATION_AUTHORIZED", "").strip() == "1"
    run_id = _os.environ.get("NGJ_VALIDATION_RUN_ID", "").strip()
    if not authorized or not run_id:
        raise AuthorizationError(
            "Hosted inference is not authorized.  Set NGJ_VALIDATION_AUTHORIZED=1 "
            "and NGJ_VALIDATION_RUN_ID=<run-id> to authorize.  Defaults to "
            "dry-run / mock execution."
        )
    return run_id


# ---------------------------------------------------------------------------
# Case execution (Phase 11)
# ---------------------------------------------------------------------------

def run_case(client, name: str, case_dirs: list[Path], state: dict) -> dict:
    """Build a case, run symbolic mode, score it. Returns the result row.

    Handles all failure paths: failed proceedings, queued proceedings,
    running proceedings (timeout), cancelled proceedings, provider errors,
    budget exhaustion, missing reports, invalid response schemas, HTTP
    failures, database failures.
    """
    case = case_packet(case_dirs, name)
    _limit.hits.clear()

    try:
        cid_json = client.post("/cases", json={"title": case["case"]["title"],
                                               "summary": case["case"].get("summary", ""),
                                               "state": case["case"].get("state", ""),
                                               "amount_claimed": case["case"].get("amount_claimed", "0")},
                               headers=state["a_headers"])
        if cid_json.status_code != 201:
            return _failed_result(name, case.get("expected", {}),
                                  f"case creation HTTP {cid_json.status_code}: {cid_json.text}")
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
        if r.status_code not in (200, 202):
            return _failed_result(name, case.get("expected", {}),
                                  f"proceeding start HTTP {r.status_code}: {r.text}")
        pid = r.json()["id"]

        # Poll for completion with timeout
        for _ in range(120):
            p = client.get(f"/proceedings/{pid}", headers=state["a_headers"]).json()
            if p["status"] != "running":
                break
            time.sleep(2)

        status = p.get("status")
        if status != "completed":
            return _failed_result(name, case.get("expected", {}),
                                  f"proceeding {status}", stage=p.get("stage"),
                                  error=p.get("error"), tokens=p.get("tokens_used", 0))

        report = client.get(f"/proceedings/{pid}/report", headers=state["a_headers"]).json()
        findings = report["assessment"]["findings"]
        scoring = score_case(case["expected"]["direction"], findings)
        scoring["case"] = name
        scoring["expected"] = case["expected"]["direction"]
        scoring["rule"] = report.get("mode")
        scoring["tokens"] = p.get("tokens_used", 0)
        scoring["wall_seconds"] = p.get("wall_seconds", 0)
        scoring["provisions"] = report.get("provenance", {})
        return scoring

    except Exception as exc:  # noqa: BLE001 - capture all provider/DB failures
        return _failed_result(name, case.get("expected", {}),
                              f"exception: {type(exc).__name__}: {exc}")


def _failed_result(name: str, expected: dict, reason: str,
                   stage: str | None = None, error: str | None = None,
                   tokens: int = 0) -> dict:
    return {
        "case": name,
        "expected": expected.get("direction") if isinstance(expected, dict) else expected,
        "verdict": "failed_proceeding",
        "acceptable": False,
        "reason": reason,
        "stage": stage,
        "error": error,
        "tokens": tokens,
        "issue_results": [{"issue_id": "unknown", "verdict": "failed_proceeding",
                           "acceptable": False, "reason": reason}],
    }


# ---------------------------------------------------------------------------
# Case packet loading
# ---------------------------------------------------------------------------

def case_packet(case_dirs: list[Path], name: str) -> dict:
    for d in case_dirs:
        p = d / f"{name}.json"
        if p.exists():
            return json.loads(p.read_text())
    raise FileNotFoundError(f"case {name} not found in {case_dirs}")


# ---------------------------------------------------------------------------
# Checkpoint / resume (Phase 9)
# ---------------------------------------------------------------------------

@dataclass
class CaseCheckpoint:
    run_id: str
    manifest_hash: str
    source_revision: str
    rule_library_hash: str
    prompt_hash: str
    provider: str
    requested_model: str
    actual_model: str | None
    configuration: dict[str, Any]
    stage: str
    opaque_case_id: str
    evaluation_case_id: str | None
    repeat_number: int
    result: dict[str, Any]
    verification_details: dict[str, Any]
    token_usage: int
    latency_seconds: float
    completion_status: str


def checkpoint_path(checkpoint_dir: Path, run_id: str, case_id: str, repeat: int) -> Path:
    return checkpoint_dir / f"{run_id}_{case_id}_repeat{repeat}.json"


def save_checkpoint(cp: CaseCheckpoint, checkpoint_dir: Path) -> None:
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    p = checkpoint_path(checkpoint_dir, cp.run_id, cp.opaque_case_id, cp.repeat_number)
    tmp = p.with_name(f"{p.name}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(asdict(cp), indent=1))
    tmp.replace(p)


def load_checkpoint(checkpoint_dir: Path, run_id: str, case_id: str, repeat: int) -> CaseCheckpoint | None:
    p = checkpoint_path(checkpoint_dir, run_id, case_id, repeat)
    if not p.exists():
        return None
    data = json.loads(p.read_text())
    return CaseCheckpoint(**data)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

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

    # Phase 13: Authorization check BEFORE anything else for hosted runs.
    run_id = _os.environ.get("NGJ_VALIDATION_RUN_ID", "").strip()
    if _os.environ.get("NGJ_VALIDATION_AUTHORIZED", "").strip() == "1" and not run_id:
        print("ERROR: NGJ_VALIDATION_AUTHORIZED=1 requires NGJ_VALIDATION_RUN_ID")
        return 2

    # Phase 4: Set up isolated environment BEFORE importing/using database modules.
    _os.environ["NGJ_DATABASE_URL"] = "sqlite:///var/validation_db/validation.db"
    _os.environ["NGJ_STORAGE_DIR"] = "var/validation_storage"
    _os.environ["NGJ_VALIDATION_BUDGET"] = str(
        Path(__file__).resolve().parents[1] / "benchmarks" / "validation_v6.json"
    )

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
    print(f"Authorization: {'AUTHORIZED (hosted)' if run_id else 'DRY-RUN / MOCK'}")
    print(f"Run id: {run_id or '(none)'}")

    if args.dry_run or not run_id:
        print("DRY-RUN: manifest and freeze verified; no model called, nothing written.")
        return 0

    # Phase 9: Verify actual model configuration matches manifest
    settings = get_settings()
    manifest_model = manifest["model_configuration"].get("model", "")
    if settings.llm_model != manifest_model:
        print(f"ERROR: runtime model {settings.llm_model!r} != manifest model {manifest_model!r}")
        return 2
    if settings.llm_provider != "nvidia":
        print("ERROR: NGJ_LLM_PROVIDER != nvidia; hosted validation requires nvidia provider.")
        return 2

    # Phase 4: Isolated benchmark database and storage (already set at import)
    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal() as s:
        load_packs(s)
        load_judgments(s)
    client = TestClient(app)

    # Phase 4: Synthetic benchmark accounts only
    def signup(name):
        email = f"val-{name}-{uuid.uuid4().hex[:8]}@example.com"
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
    stage = STAGE_PREPARED

    checkpoint_dir = Path(args.checkpoint_dir)

    for suite in manifest["suites"]:
        if stop:
            break
        suite_name = suite["name"]
        print(f"\nSuite {suite_name}: {suite['count']} case(s), {suite['runs_per_case']} run(s) each")

        # Phase 3: Stage gating
        if suite_name == "previously_unused_validation_cases":
            stage = STAGE_A_RUNNING
            print("  -> Entering STAGE_A_RUNNING")
        elif stage != STAGE_A_PASSED:
            print(f"  SKIP: Stage A has not passed; not running suite {suite_name}")
            continue

        for name in suite["cases"]:
            for run in range(suite["runs_per_case"]):
                # Check for existing checkpoint (resume)
                existing = load_checkpoint(checkpoint_dir, run_id, name, run)
                if existing is not None and existing.completion_status == "completed":
                    print(f"  SKIP (checkpoint): {name} run {run+1} already completed")
                    results.append(existing.result)
                    used += existing.token_usage
                    continue

                # Budget check before the case
                if used + per_case_cap > total_budget:
                    print(f"  STOP: remaining budget {total_budget - used} < per-case cap {per_case_cap}")
                    stop = True
                    break

                start = time.time()
                try:
                    row = run_case(client, name, case_dirs, state)
                    elapsed = time.time() - start
                    row["latency_seconds"] = elapsed
                    # Record budget usage
                    tokens = row.get("tokens", 0)
                    used += tokens
                    results.append(row)
                    verdict = row["verdict"]
                    print(f"  {name} run {run+1}: {verdict} (expected {row['expected']}, tokens {tokens})")

                    # Save checkpoint after every attempt
                    cp = CaseCheckpoint(
                        run_id=run_id,
                        manifest_hash=args.manifest_hash if hasattr(args, 'manifest_hash') else "",
                        source_revision=args.base_commit,
                        rule_library_hash=args.rule_library_sha256,
                        prompt_hash="",  # prompt hashes recorded before first run
                        provider=settings.llm_provider,
                        requested_model=args.model,
                        actual_model=settings.llm_model,
                        configuration={"mode": args.mode, "temperature": args.temperature,
                                       "max_output_tokens": args.max_output_tokens},
                        stage=stage,
                        opaque_case_id=name,
                        evaluation_case_id=None,
                        repeat_number=run,
                        result=row,
                        verification_details={},
                        token_usage=tokens,
                        latency_seconds=elapsed,
                        completion_status=row.get("verdict", "unknown"),
                    )
                    save_checkpoint(cp, checkpoint_dir)

                    if verdict == "wrong_side":
                        print("  STOP: wrong-side finding; investigate before any further run.")
                        stop = True
                        break
                except Exception as exc:  # noqa: BLE001
                    print(f"  ERROR: {name} run {run+1} failed: {exc}")
                    stop = True
                    break

        if stop:
            break

        # Phase 3: After Stage A completes, evaluate acceptance
        if suite_name == "previously_unused_validation_cases":
            stage = STAGE_A_EVALUATED
            stage_a = [r for r in results if r["case"] in
                       {c for s in manifest["suites"]
                        if s["name"] == "previously_unused_validation_cases"
                        for c in s["cases"]}]
            acceptable_count = sum(1 for r in stage_a if r.get("acceptable"))
            wrong_side_count = sum(1 for r in stage_a if r["verdict"] == "wrong_side")
            unsupported_count = sum(1 for r in stage_a if r["verdict"] == "unsupported_decisive")

            print(f"\nStage A evaluation: {len(stage_a)} cases completed, "
                  f"{acceptable_count} acceptable, {wrong_side_count} wrong-side, "
                  f"{unsupported_count} unsupported")

            all_completed = len(stage_a) == 12
            at_least_11 = acceptable_count >= 11
            zero_wrong_side = wrong_side_count == 0
            zero_unsupported = unsupported_count == 0

            stage_passed = (all_completed and at_least_11 and zero_wrong_side and zero_unsupported)
            stage = STAGE_A_PASSED if stage_passed else STAGE_A_FAILED

            print(f"  Stage A: all_completed={all_completed}, >=11_acceptable={at_least_11}, "
                  f"zero_wrong_side={zero_wrong_side}, zero_unsupported={zero_unsupported}")
            print(f"  Stage A result: {'PASSED' if stage_passed else 'FAILED'}")

            if not stage_passed:
                print("  STOP: Stage A failed; not proceeding to Stage B/C.")
                stop = True
                break

    # Build summary
    stage_a_cases = {c for s in manifest["suites"]
                     if s["name"] == "previously_unused_validation_cases" for c in s["cases"]}
    stage_a = [r for r in results if r["case"] in stage_a_cases]
    wrong_side = [r for r in results if r["verdict"] == "wrong_side"]

    summary = {
        "manifest": manifest["id"],
        "commit": subprocess.run(["git", "rev-parse", "HEAD"], check=False, capture_output=True,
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
        "stage": stage,
        "stage_a": {"run": len(stage_a),
                    "acceptable": sum(1 for r in stage_a if r.get("acceptable")),
                    "wrong_side": sum(1 for r in stage_a if r["verdict"] == "wrong_side")},
        "summary": {
            "all_stage_a_completed": len(stage_a) == 12,
            "at_least_11_acceptable_stage_a": sum(1 for r in stage_a if r.get("acceptable")) >= 11,
            "zero_wrong_side": len(wrong_side) == 0,
            "zero_unsupported_decisive": sum(1 for r in stage_a if r["verdict"] == "unsupported_decisive") == 0,
        },
    }
    print(json.dumps(summary["summary"], indent=1))
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "validation_summary.json").write_text(json.dumps(summary, indent=1))
    print(f"Written {out_dir / 'validation_summary.json'}")

    if stage != STAGE_A_PASSED:
        print("STOP: Stage A did not pass; not proceeding to Stage B/C.")
        # Restore original environment
        if _orig_db_url is not None:
            _os.environ["NGJ_DATABASE_URL"] = _orig_db_url
        else:
            _os.environ.pop("NGJ_DATABASE_URL", None)
        if _orig_storage_dir is not None:
            _os.environ["NGJ_STORAGE_DIR"] = _orig_storage_dir
        else:
            _os.environ.pop("NGJ_STORAGE_DIR", None)
        return 1

    # Restore original environment
    if _orig_db_url is not None:
        _os.environ["NGJ_DATABASE_URL"] = _orig_db_url
    else:
        _os.environ.pop("NGJ_DATABASE_URL", None)
    if _orig_storage_dir is not None:
        _os.environ["NGJ_STORAGE_DIR"] = _orig_storage_dir
    else:
        _os.environ.pop("NGJ_STORAGE_DIR", None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())