"""Budget concurrency and ledger integrity tests (Phases 4, 5, 6).

Tests the TokenLedger and TokenBudget classes for:
- Thread-safe reserve/record/stop (Phase 4)
- Fail closed on ledger corruption (Phase 5)
- Accurate reservation accounting (Phase 6)
"""
from __future__ import annotations

import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

sys.path.insert(0, "packages")

from ngj.agents.budget import (
    BudgetExceeded,
    LedgerCorruptError,
    TokenBudget,
    TokenLedger,
)

MANIFEST = {
    "token_budget": {
        "proposed_maximum_tokens": 50000,
        "per_case_upper_bound_tokens": 10000,
    },
    "model_configuration": {"model": "test-model"},
}


# ---------------------------------------------------------------------------
# Phase 4: Concurrency safety
# ---------------------------------------------------------------------------

def test_reserve_is_atomic_under_concurrency(tmp_path):
    """Multiple threads reserving simultaneously must not overspend the budget."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=10000, per_case_cap=10000,
        run_id="test-run", manifest_hash="abc123", path=ledger_path,
    )

    results = {"success": 0, "rejected": 0, "errors": []}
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

    # 20 reservations of 600 = 12000 > 10000 budget, so some must be rejected
    assert results["success"] > 0
    assert results["rejected"] > 0
    assert ledger.reserved <= 10000, f"Overspent: {ledger.reserved} > 10000"
    assert ledger.remaining() >= 0


def test_record_releases_reservation(tmp_path):
    """record() must release the matching reservation."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=10000, per_case_cap=10000,
        run_id="test-run", manifest_hash="abc123", path=ledger_path,
    )

    rid = ledger.reserve(1000, case_id="case-1")
    assert ledger.reserved == 1000
    assert ledger.remaining() == 9000

    ledger.record("case-1", 300, 200, reservation_id=rid)
    assert ledger.used == 500
    assert ledger.reserved == 0
    assert ledger.remaining() == 9500


def test_record_without_reservation_still_charges_usage(tmp_path):
    """record() without a reservation still charges actual usage."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=10000, per_case_cap=10000,
        run_id="test-run", manifest_hash="abc123", path=ledger_path,
    )

    ledger.record("case-1", 400, 100)
    assert ledger.used == 500
    assert ledger.remaining() == 9500


def test_case_cap_includes_outstanding_reservations(tmp_path):
    """Per-case affordability includes outstanding reservations."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=100000, per_case_cap=5000,
        run_id="test-run", manifest_hash="abc123", path=ledger_path,
    )

    ledger.reserve(3000, case_id="case-1")
    assert ledger.case_remaining("case-1") == 2000

    try:
        ledger.reserve(2500, case_id="case-1")
        assert False, "Should have raised BudgetExceeded"
    except BudgetExceeded:
        pass


def test_total_budget_exhaustion_stops_ledger(tmp_path):
    """Total budget exhaustion stops the ledger."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=5000, per_case_cap=10000,
        run_id="test-run", manifest_hash="abc123", path=ledger_path,
    )

    # Reserve the full budget - remaining becomes 0, which stops the ledger
    ledger.reserve(5000, case_id="case-1")
    assert ledger.stopped is True
    assert ledger.remaining() == 0

    try:
        ledger.reserve(100, case_id="case-2")
        assert False, "Should have raised BudgetExceeded"
    except BudgetExceeded:
        pass


# ---------------------------------------------------------------------------
# Phase 5: Ledger corruption / fail closed
# ---------------------------------------------------------------------------

def test_load_corrupt_json_raises(tmp_path):
    """A corrupted ledger file must raise LedgerCorruptError."""
    ledger_path = tmp_path / "ledger.json"
    ledger_path.write_text('{"schema_version": 1, "run')

    try:
        TokenLedger.load(
            total_budget=10000, per_case_cap=10000,
            run_id="run-1", manifest_hash="abc", path=ledger_path,
        )
        assert False, "Should have raised LedgerCorruptError"
    except LedgerCorruptError:
        pass


def test_load_truncated_json_raises(tmp_path):
    """A truncated ledger file must raise LedgerCorruptError."""
    ledger_path = tmp_path / "ledger.json"
    ledger_path.write_text('{"schema_version": 1, "run')

    try:
        TokenLedger.load(
            total_budget=10000, per_case_cap=10000,
            run_id="run-1", manifest_hash="abc", path=ledger_path,
        )
        assert False, "Should have raised LedgerCorruptError"
    except LedgerCorruptError:
        pass


def test_load_wrong_run_id_raises(tmp_path):
    """A ledger belonging to a different run must raise."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=10000, per_case_cap=10000,
        run_id="run-1", manifest_hash="abc", path=ledger_path,
    )
    ledger.save()

    try:
        TokenLedger.load(
            total_budget=10000, per_case_cap=10000,
            run_id="run-2", manifest_hash="abc", path=ledger_path,
        )
        assert False, "Should have raised LedgerCorruptError"
    except LedgerCorruptError:
        pass


def test_load_wrong_manifest_hash_raises(tmp_path):
    """A ledger belonging to a different manifest must raise."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=10000, per_case_cap=10000,
        run_id="run-1", manifest_hash="hash-a", path=ledger_path,
    )
    ledger.save()

    try:
        TokenLedger.load(
            total_budget=10000, per_case_cap=10000,
            run_id="run-1", manifest_hash="hash-b", path=ledger_path,
        )
        assert False, "Should have raised LedgerCorruptError"
    except LedgerCorruptError:
        pass


def test_load_wrong_schema_version_raises(tmp_path):
    """A ledger with wrong schema version must raise."""
    ledger_path = tmp_path / "ledger.json"
    data = {
        "schema_version": 999,
        "run_id": "run-1",
        "manifest_hash": "abc",
        "used": 0,
        "reserved": 0,
        "stopped": False,
        "stop_reason": "",
        "truncated_cases": [],
        "cases": {},
        "reservations": {},
    }
    ledger_path.write_text(json.dumps(data))

    try:
        TokenLedger.load(
            total_budget=10000, per_case_cap=10000,
            run_id="run-1", manifest_hash="abc", path=ledger_path,
        )
        assert False, "Should have raised LedgerCorruptError"
    except LedgerCorruptError:
        pass


# ---------------------------------------------------------------------------
# Phase 6: Reservation accounting
# ---------------------------------------------------------------------------

def test_reservation_released_on_record(tmp_path):
    """record() with matching reservation_id releases the reservation."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=10000, per_case_cap=10000,
        run_id="test-run", manifest_hash="abc123", path=ledger_path,
    )

    rid = ledger.reserve(1000, case_id="case-1")
    assert ledger.reserved == 1000

    ledger.record("case-1", 300, 200, reservation_id=rid)
    assert ledger.used == 500
    assert ledger.reserved == 0
    assert ledger.remaining() == 9500


def test_record_without_reservation_does_not_release_anything(tmp_path):
    """record() without reservation_id must not release any reservation."""
    ledger_path = tmp_path / "ledger.json"
    ledger = TokenLedger(
        total_budget=10000, per_case_cap=10000,
        run_id="test-run", manifest_hash="abc123", path=ledger_path,
    )

    ledger.reserve(1000, case_id="case-1")
    ledger.record("case-1", 100, 50)
    assert ledger.reserved == 1000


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
# TokenBudget integration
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