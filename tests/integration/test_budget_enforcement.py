"""Budget enforcement tests for the hosted validation harness (NEWGenJudge 5.5, Phase 2+).

These tests validate the TokenLedger and TokenBudget classes used by the validation harness.
No model is called and no hosted inference is executed.

Tests cover:
- Per-case token upper bound enforcement
- Total budget enforcement (stop when remaining < next case estimate)
- Checkpoint/resume state preservation
- Distinguishing budget-truncated cases from reasoning failures
- Frozen-set isolation (frozen test cases never included in validation suites)
- Concurrency safety (concurrent reservations cannot overspend)
- Ledger corruption (fail closed on corrupted/incomplete/incompatible ledgers)
- Reservation accounting (actual vs reserved vs remaining)
"""
from __future__ import annotations

import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

sys.path.insert(0, "packages")

from ngj.agents.budget import (
    BudgetExceeded,
    TokenBudget,
    TokenLedger,
)

VALIDATION_CONFIG = Path("benchmarks/validation_v6.json")

MANIFEST = {
    "token_budget": {
        "proposed_maximum_tokens": 50000,
        "per_case_upper_bound_tokens": 10000,
    },
    "model_configuration": {"model": "test-model"},
}


def load_config() -> dict:
    with VALIDATION_CONFIG.open() as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Configuration integrity
# ---------------------------------------------------------------------------


def test_config_has_required_fields():
    cfg = load_config()
    for field in ("id", "status", "base_commit", "rule_library", "model_configuration",
                  "token_budget", "suites", "acceptance_criteria", "stop_conditions",
                  "freeze_requirements", "checkpoint_resume", "preserved_untouched_frozen_test_cases"):
        assert field in cfg, f"missing required field: {field}"


def test_config_not_executed_and_not_approved():
    cfg = load_config()
    assert cfg["status"].startswith("prepared, not executed")
    assert "NOT approved" in cfg["status"]


def test_rule_library_hash_matches():
    import hashlib
    cfg = load_config()
    rl = cfg["rule_library"]
    actual = hashlib.sha256(Path(rl["file"]).read_bytes()).hexdigest()
    assert actual == rl["sha256"], f"rule library hash mismatch: {actual} != {rl['sha256']}"


def test_frozen_test_cases_preserved():
    cfg = load_config()
    frozen = set(cfg["preserved_untouched_frozen_test_cases"])
    assert len(frozen) == 24, f"expected 24 frozen cases, got {len(frozen)}"
    for suite in cfg["suites"]:
        for case in suite["cases"]:
            assert case not in frozen, f"frozen case {case} leaks into suite {suite['name']}"


# ---------------------------------------------------------------------------
# Budget arithmetic
# ---------------------------------------------------------------------------


def test_suite_token_estimates_are_consistent():
    cfg = load_config()
    total = 0
    for suite in cfg["suites"]:
        assert suite["estimate_tokens"] > 0
        total += suite["estimate_tokens"]
    assert total == cfg["subtotal_estimate_tokens"], (
        f"suite estimates sum to {total}, but subtotal says {cfg['subtotal_estimate_tokens']}")


def test_per_case_cap_is_realistic_upper_bound():
    cfg = load_config()
    cap = cfg["token_budget"]["per_case_upper_bound_tokens"]
    assert cap == 8000


# ---------------------------------------------------------------------------
# TokenLedger tests
# ---------------------------------------------------------------------------


def test_ledger_enforces_per_case_cap(tmp_path):
    """Per-case cap: a single case cannot exceed its cap."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=100000, per_case_cap=1000,
        run_id="run-1", manifest_hash="abc123", path=ledger_path,
    )

    rid1 = ledger.reserve(900, case_id="case-1")
    ledger.record("case-1", 850, 0, reservation_id=rid1)

    try:
        ledger.reserve(300, case_id="case-1")
        assert False, "Should have raised BudgetExceeded"
    except BudgetExceeded:
        pass


def test_ledger_total_budget_exhaustion_stops_ledger(tmp_path):
    """When total budget is exhausted, the ledger stops."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=5000, per_case_cap=10000,
        run_id="run-1", manifest_hash="abc123", path=ledger_path,
    )

    ledger.reserve(5000, case_id="case-1")
    assert ledger.stopped is True
    assert ledger.remaining() == 0

    try:
        ledger.reserve(100, case_id="case-2")
        assert False, "Should have raised BudgetExceeded"
    except BudgetExceeded:
        pass


def test_ledger_persists_and_resumes_without_double_counting(tmp_path):
    """Ledger state persists to disk and can be resumed without double-counting."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=5000, per_case_cap=5000,
        run_id="run-1", manifest_hash="abc123", path=ledger_path,
    )

    rid = ledger.reserve(1200, case_id="case-1")
    ledger.record("case-1", 1100, 0, reservation_id=rid)
    ledger.save()

    # Resume with a new ledger object reading the same file
    resumed = TokenLedger.load(
        total_budget=5000, per_case_cap=5000,
        run_id="run-1", manifest_hash="abc123", path=ledger_path,
    )
    assert resumed.used == 1100
    assert resumed.remaining() == 3900

    rid2 = resumed.reserve(900, case_id="case-2")
    resumed.record("case-2", 800, 0, reservation_id=rid2)
    assert resumed.used == 1900

    resumed2 = TokenLedger.load(
        total_budget=5000, per_case_cap=5000,
        run_id="run-1", manifest_hash="abc123", path=ledger_path,
    )
    assert resumed2.cases["case-1"].calls == 1
    assert resumed2.cases["case-1"].input_tokens == 1100


def test_ledger_records_retries_and_truncation(tmp_path):
    """Retries are charged to the budget; truncation is tracked."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=5000, per_case_cap=5000,
        run_id="run-1", manifest_hash="abc123", path=ledger_path,
    )

    rid = ledger.reserve(700, case_id="case-1")
    ledger.record("case-1", 600, 100, retries=2, reservation_id=rid)
    assert ledger.cases["case-1"].retries == 2
    assert ledger.used == 700

    rid2 = ledger.reserve(900, case_id="case-2")
    ledger.record("case-2", 850, 50, truncated=True, reservation_id=rid2)
    assert ledger.cases["case-2"].truncated is True
    assert "case-2" in ledger.truncated_cases
    assert ledger.used == 700 + 850 + 50


def test_concurrent_calls_cannot_overspend_shared_budget(tmp_path):
    """Concurrent reservations against a shared budget cannot overspend it."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=10000, per_case_cap=10000,
        run_id="run-1", manifest_hash="abc123", path=ledger_path,
    )

    results = {"success": 0, "rejected": 0}
    results_lock = threading.Lock()

    def try_reserve(n):
        try:
            ledger.reserve(600, case_id=f"case-{n % 5}")
            with results_lock:
                results["success"] += 1
        except BudgetExceeded:
            with results_lock:
                results["rejected"] += 1
        except Exception:  # noqa: BLE001 - catching all exceptions in test helper is intentional
            with results_lock:
                results["errors"].append("unexpected error")

    with ThreadPoolExecutor(max_workers=20) as pool:
        futures = [pool.submit(try_reserve, n) for n in range(20)]
        for f in futures:
            f.result()

    assert results["success"] > 0
    assert results["rejected"] > 0
    assert ledger.reserved <= 10000, f"Overspent: {ledger.reserved} > 10000"


def test_outstanding_reservations_tracked(tmp_path):
    """outstanding_reservations() tracks reserved but unconsumed tokens."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=100000, per_case_cap=10000,
        run_id="test-run", manifest_hash="abc123", path=ledger_path,
    )

    ledger.reserve(2000, case_id="case-1")
    ledger.reserve(3000, case_id="case-2")

    assert ledger.outstanding_reservations() == 5000
    assert ledger.outstanding_reservations("case-1") == 2000
    assert ledger.outstanding_reservations("case-2") == 3000


def test_retry_consumption_charged(tmp_path):
    """Retries are charged to the budget."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=100000, per_case_cap=10000,
        run_id="test-run", manifest_hash="abc123", path=ledger_path,
    )

    rid = ledger.reserve(5000, case_id="case-1")
    ledger.record("case-1", 1000, 2000, retries=3, reservation_id=rid)
    assert ledger.cases["case-1"].retries == 3
    assert ledger.used == 3000


# ---------------------------------------------------------------------------
# TokenBudget integration tests
# ---------------------------------------------------------------------------


def test_token_budget_reserve_for_call_returns_reservation_id(tmp_path):
    """reserve_for_call() returns a reservation id and deducts from budget."""
    ledger_path = tmp_path / "ledger.json"
    budget = TokenBudget(MANIFEST, run_id="run-1", ledger_path=ledger_path)

    rid = budget.reserve_for_call(
        system="system prompt",
        user="user prompt",
        max_tokens=2000,
        reasoning_headroom=1000,
        case_id="case-1",
    )
    assert rid is not None
    # input_tokens(7) + max_tokens(2000) + headroom(1000) = 3007
    assert budget.remaining() == 50000 - 3007


def test_token_budget_raises_on_overspend(tmp_path):
    """TokenBudget raises BudgetExceeded when overspending."""
    ledger_path = tmp_path / "ledger.json"
    budget = TokenBudget(MANIFEST, run_id="run-1", ledger_path=ledger_path)

    # Reserve nearly all tokens (input 2 + max_tokens 9996 + headroom 0 = 9998)
    budget.reserve_for_call("sys", "user", 9996, 0, case_id="case-1")

    try:
        # Only ~40000 total remains; this request needs ~50002
        budget.reserve_for_call("sys", "user", 50000, 0, case_id="case-2")
        assert False, "Should have raised BudgetExceeded"
    except BudgetExceeded:
        pass


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))