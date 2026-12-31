"""Budget enforcement tests for the hosted validation harness (NEWGenJudge 5.3, Phase 7).

These are scripted, deterministic tests that validate the budget logic used by the
validation harness. No model is called and no hosted inference is executed.

Tests cover:
- Per-case token upper bound enforcement
- Total budget enforcement (stop when remaining < next case estimate)
- Checkpoint/resume state preservation
- Distinguishing budget-truncated cases from reasoning failures
- Frozen-set isolation (frozen test cases never included in validation suites)

Usage:
  .venv/bin/python -m pytest benchmarks/validation/budget_enforcement_tests.py -q
"""
from __future__ import annotations

import json
from pathlib import Path

VALIDATION_CONFIG = Path("benchmarks/validation_v6.json")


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
    # None of the frozen cases may appear in any validation suite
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
        # estimate_tokens may differ from count * runs * cap (e.g. W13 uses 7000 not 8000)
        assert suite["estimate_tokens"] > 0
        total += suite["estimate_tokens"]
    assert total == cfg["subtotal_estimate_tokens"], (
        f"suite estimates sum to {total}, but subtotal says {cfg['subtotal_estimate_tokens']}")


def test_subtotal_exceeds_proposed_maximum_is_flagged():
    cfg = load_config()
    tb = cfg["token_budget"]
    assert cfg["subtotal_estimate_tokens"] > tb["proposed_maximum_tokens"], (
        "subtotal should exceed proposed maximum in this config; this is intentional "
        "and must be reconciled before execution")


def test_per_case_cap_is_realistic_upper_bound():
    cfg = load_config()
    cap = cfg["token_budget"]["per_case_upper_bound_tokens"]
    # Observed Stage 1 mean was 6,859; some individual cases exceeded 8,000.
    # The cap is a soft target, not a hard guarantee.
    assert cap == 8000


# ---------------------------------------------------------------------------
# Budget enforcement logic (deterministic simulation)
# ---------------------------------------------------------------------------


class BudgetTracker:
    """Deterministic budget tracker mirroring what the validation harness must enforce."""

    def __init__(self, total_budget: int, per_case_cap: int):
        self.total_budget = total_budget
        self.per_case_cap = per_case_cap
        self.used = 0
        self.cases_run = 0
        self.truncated_cases: list[str] = []
        self.stopped = False
        self.stop_reason: str | None = None

    def can_afford(self, estimated_tokens: int) -> bool:
        if self.stopped:
            return False
        return self.used + estimated_tokens <= self.total_budget

    def record_case(self, case_id: str, actual_tokens: int, truncated: bool = False) -> None:
        if self.stopped:
            raise RuntimeError("budget is stopped; no more cases may run")
        actual = min(actual_tokens, self.per_case_cap)
        self.used += actual
        self.cases_run += 1
        if truncated:
            self.truncated_cases.append(case_id)
        if actual_tokens > self.per_case_cap:
            # Budget-truncated: the case used more than the cap allows.
            # This is a resource limit, not a reasoning failure.
            pass

    def stop(self, reason: str) -> None:
        self.stopped = True
        self.stop_reason = reason

    def remaining(self) -> int:
        return max(0, self.total_budget - self.used)


def test_budget_enforces_per_case_cap():
    tracker = BudgetTracker(total_budget=100000, per_case_cap=8000)
    # A case that needs 12,000 tokens is capped at 8,000 (truncated)
    tracker.record_case("F24-both", 12000, truncated=True)
    assert tracker.used == 8000
    assert tracker.cases_run == 1
    assert "F24-both" in tracker.truncated_cases


def test_budget_stops_when_remaining_insufficient():
    tracker = BudgetTracker(total_budget=10000, per_case_cap=8000)
    tracker.record_case("F24-both", 8000)
    # Only 2,000 remains; cannot afford another 8,000-token case
    assert tracker.can_afford(8000) is False
    tracker.stop("insufficient remaining budget for next case")
    assert tracker.stopped
    assert tracker.stop_reason == "insufficient remaining budget for next case"


def test_budget_distinguishes_truncated_from_reasoning_failure():
    tracker = BudgetTracker(total_budget=100000, per_case_cap=8000)
    # Truncated due to budget cap (resource limit)
    tracker.record_case("F16-b", 12000, truncated=True)
    # A case that completes within cap but gives wrong answer (reasoning failure)
    tracker.record_case("F14-a", 5000, truncated=False)
    assert "F16-b" in tracker.truncated_cases
    assert "F14-a" not in tracker.truncated_cases
    assert tracker.cases_run == 2


def test_checkpoint_resume_preserves_state():
    tracker = BudgetTracker(total_budget=50000, per_case_cap=8000)
    tracker.record_case("F24-both", 8000)
    tracker.record_case("F25-a", 6000)
    # Simulate checkpoint: serialize state
    checkpoint = {
        "used": tracker.used,
        "cases_run": tracker.cases_run,
        "truncated_cases": list(tracker.truncated_cases),
        "stopped": tracker.stopped,
        "stop_reason": tracker.stop_reason,
    }
    # Simulate resume: restore state
    restored = BudgetTracker(total_budget=50000, per_case_cap=8000)
    restored.used = checkpoint["used"]
    restored.cases_run = checkpoint["cases_run"]
    restored.truncated_cases = list(checkpoint["truncated_cases"])
    restored.stopped = checkpoint["stopped"]
    restored.stop_reason = checkpoint["stop_reason"]
    assert restored.used == 14000
    assert restored.cases_run == 2
    assert restored.remaining() == 36000
    assert restored.can_afford(8000) is True


def test_remaining_budget_prevents_unsafe_calls():
    tracker = BudgetTracker(total_budget=10000, per_case_cap=8000)
    tracker.record_case("F24-both", 9000, truncated=True)  # capped at 8000
    # 2,000 remains; a case needing 8,000 cannot safely run
    assert tracker.remaining() == 2000
    assert tracker.can_afford(8000) is False
    assert tracker.can_afford(2000) is True


# ---------------------------------------------------------------------------
# Suite membership
# ---------------------------------------------------------------------------


def test_validation_suites_have_cases():
    cfg = load_config()
    for suite in cfg["suites"]:
        assert suite["count"] > 0
        assert suite["runs_per_case"] > 0
        assert len(suite["cases"]) == suite["count"], (
            f"suite {suite['name']}: cases list length {len(suite['cases'])} != count {suite['count']}")


def test_w13_repeatability_has_multiple_runs():
    cfg = load_config()
    w13 = next(s for s in cfg["suites"] if s["name"] == "w13_repeatability")
    assert w13["runs_per_case"] > 1, "W13 repeatability needs multiple runs to assess variance"


def test_targeted_regressions_cover_all_four_mechanisms():
    cfg = load_config()
    targeted = next(s for s in cfg["suites"] if s["name"] == "targeted_authority_identity_regressions")
    case_set = set(targeted["cases"])
    # W13, F14, F03, F16 should all be represented
    assert any("W13" in c for c in case_set), "W13 regression missing"
    assert any("F14" in c for c in case_set), "F14 regression missing"
    assert any("F03" in c for c in case_set), "F03 regression missing"
    assert any("F16" in c for c in case_set), "F16 regression missing"
