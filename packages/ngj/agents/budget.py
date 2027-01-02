"""Token budget enforcement for hosted validation runs (NEWGenJudge 5.5, Phase 2).

``BudgetExceeded`` is raised *before* any provider call the remaining capacity
cannot safely cover, so a hosted validation never silently overspends.  Usage is
tracked in a persistent cumulative ledger (``var/budget_ledger.json``) so an
interrupted run can resume without re-running completed cases and without
double-counting anything already charged.

This is the *actual* enforcement point: :class:`OpenAICompatible` holds a
:class:`TokenBudget` and consults it on every :meth:`complete` attempt, retry
included.  A stand-alone simulation is not enough, so the provider itself
refuses unauthorized calls.

Token counts are not prices: pricing for the NVIDIA account has never been
verified, and a token cap is not a financial spending limit.
"""
from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

LEDGER_PATH = Path(os.environ.get("NGJ_BUDGET_LEDGER", "var/budget_ledger.json"))

# Conservative characters-per-token estimate: English text runs about 4
# characters per token; round up so estimates never flatter the model.
CHARS_PER_TOKEN = 4


class BudgetExceeded(RuntimeError):
    """The budget cannot safely cover the next call; the call is not made."""


@dataclass
class CaseUsage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    retries: int = 0
    truncated: bool = False


@dataclass
class TokenLedger:
    """Persistent cumulative usage ledger.  One instance per budget manifest.

    Reservations are consumptive: :meth:`reserve` deducts from the remaining
    budget up front, so concurrent calls can never overspend, and :meth:`record`
    adds the *actual* usage afterwards.  The headroom between a reservation and
    the actual usage is dead capacity: that is the conservative behaviour this
    engine wants, since a call may consume up to its reservation at any moment.
    """

    total_budget: int
    per_case_cap: int
    path: Path = LEDGER_PATH
    used: int = 0
    reserved: int = 0
    cases: dict[str, CaseUsage] = field(default_factory=dict)
    truncated_cases: list[str] = field(default_factory=list)
    stopped: bool = False
    stop_reason: str = ""
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    @classmethod
    def load(cls, total_budget: int, per_case_cap: int, path: Path = LEDGER_PATH) -> TokenLedger:
        led = cls(total_budget=total_budget, per_case_cap=per_case_cap, path=path)
        if path.exists():
            try:
                data = json.loads(path.read_text())
            except (json.JSONDecodeError, OSError):
                data = {}
            led.used = int(data.get("used", 0))
            led.reserved = int(data.get("reserved", 0))
            led.stopped = bool(data.get("stopped", False))
            led.stop_reason = data.get("stop_reason", "")
            led.truncated_cases = list(data.get("truncated_cases", []))
            led.cases = {cid: CaseUsage(**u) for cid, u in data.get("cases", {}).items()}
        return led

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(f"{self.path.name}.{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps({
            "used": self.used,
            "reserved": self.reserved,
            "stopped": self.stopped,
            "stop_reason": self.stop_reason,
            "truncated_cases": self.truncated_cases,
            "cases": {cid: {"calls": u.calls, "input_tokens": u.input_tokens,
                            "output_tokens": u.output_tokens, "retries": u.retries,
                            "truncated": u.truncated}
                      for cid, u in self.cases.items()},
        }, indent=1))
        tmp.replace(self.path)

    def remaining(self) -> int:
        return max(0, self.total_budget - self.used - self.reserved)

    def case_remaining(self, case_id: str) -> int:
        u = self.cases.get(case_id)
        case_used = (u.input_tokens + u.output_tokens) if u else 0
        return max(0, self.per_case_cap - case_used)

    def can_afford(self, estimated_tokens: int, case_id: str | None = None) -> bool:
        if self.stopped:
            return False
        return estimated_tokens <= self.remaining() and (
            case_id is None or estimated_tokens <= self.case_remaining(case_id)
        )

    def reserve(self, estimated_tokens: int, case_id: str | None = None) -> None:
        """Reserve ``estimated_tokens`` before a call.  Raises BudgetExceeded when
        the remaining total budget or the per-case cap cannot safely cover it.

        A per-case cap refusal halts only that case; the ledger keeps running for
        other cases.  Exhaustion of the total budget halts the ledger.
        """
        if not self.can_afford(estimated_tokens, case_id):
            reasons: list[str] = []
            if self.stopped:
                reasons.append(f"budget stopped ({self.stop_reason})")
            global_exhaustion = estimated_tokens > self.remaining()
            if global_exhaustion:
                reasons.append(f"need {estimated_tokens} tokens, only {self.remaining()} remain")
            if case_id is not None and estimated_tokens > self.case_remaining(case_id):
                reasons.append(f"case {case_id} needs {estimated_tokens} tokens, only "
                               f"{self.case_remaining(case_id)} of its {self.per_case_cap} cap remains")
            if global_exhaustion:
                self.stop(reasons[0] if reasons else "insufficient budget")
            raise BudgetExceeded("; ".join(reasons) or "budget exhausted")
        self.reserved += estimated_tokens
        self.save()

    def record(self, case_id: str | None, input_tokens: int, output_tokens: int,
               retries: int = 0, truncated: bool = False, reservation: int = 0) -> None:
        with self._lock:
            u = self.cases.setdefault(case_id or "__ungrouped__", CaseUsage())
            u.calls += 1
            u.input_tokens += input_tokens
            u.output_tokens += output_tokens
            u.retries += retries
            if truncated:
                u.truncated = True
                if case_id and case_id not in self.truncated_cases:
                    self.truncated_cases.append(case_id)
            self.used += input_tokens + output_tokens
            self.reserved = max(0, self.reserved - reservation)
            self.save()

    def stop(self, reason: str) -> None:
        self.stopped = True
        self.stop_reason = reason
        self.save()


class TokenBudget:
    """Manifest + ledger for one validation run.

    Loaded from a machine-readable manifest (``benchmarks/validation_v6.json``
    ``token_budget`` block).  Estimate input tokens conservatively
    (characters / 4, rounded up), reserve input + completion headroom *before*
    each provider call, and record actual usage afterwards.  Retries consume
    budget like any other call.
    """

    def __init__(self, manifest: dict[str, Any], ledger_path: Path = LEDGER_PATH):
        tb = manifest.get("token_budget", {})
        self.total_budget = int(tb.get("proposed_maximum_tokens", 0))
        self.per_case_cap = int(tb.get("per_case_upper_bound_tokens", 0))
        self.model = manifest.get("model_configuration", {}).get("model", "")
        self.ledger = TokenLedger.load(self.total_budget, self.per_case_cap, ledger_path)

    @staticmethod
    def estimate_input_tokens(text: str) -> int:
        return max(1, -(-len(text) // CHARS_PER_TOKEN))

    def reserve_for_call(self, system: str, user: str, max_tokens: int,
                         reasoning_headroom: int, case_id: str | None = None) -> int:
        """Tokens reserved before one provider attempt.  Returns the reservation."""
        input_tokens = self.estimate_input_tokens(system) + self.estimate_input_tokens(user)
        reservation = input_tokens + max_tokens + reasoning_headroom
        self.ledger.reserve(reservation, case_id)
        return reservation

    def remaining(self) -> int:
        return self.ledger.remaining()
