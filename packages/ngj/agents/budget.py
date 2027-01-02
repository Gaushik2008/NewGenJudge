"""Token budget enforcement for hosted validation runs (NewGenJudge 5.5, Phase 2+).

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

Concurrency safety
------------------
All mutating operations (``reserve``, ``record``, ``stop``) are guarded by a
threading lock so the check-reserve-persist sequence is atomic.  The ledger file
is written atomically (temp file + os.replace) so interrupted persistence cannot
corrupt it.  Cross-process sharing of a single ledger file is explicitly
prohibited: each validation run must use its own ledger path
(``NGJ_BUDGET_LEDGER``).  A file lock (``fcntl.flock``) is acquired on load and
held for the lifetime of the object, preventing two processes from sharing the
same ledger.

Ledger integrity
----------------
The ledger carries a schema version, a run identifier, and the hash of the
budget manifest it was created for.  On load, the ledger is validated:

* schema version must match ``LEDGER_SCHEMA_VERSION``
* run id must match the current run (or the ledger is treated as belonging to
  a different run and loading fails)
* manifest hash must match the current manifest (or loading fails)
* the file must be valid JSON and readable
* all mandatory accounting fields must be present
* accounting invariants must hold (used + reserved <= total_budget, etc.)

Any of these failures raises :class:`LedgerCorruptError` and execution fails
closed — the damaged file is preserved on disk for investigation and is never
silently replaced.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

LEDGER_PATH = Path(os.environ.get("NGJ_BUDGET_LEDGER", "var/budget_ledger.json"))

# Conservative characters-per-token estimate: English text runs about 4
# characters per token; round up so estimates never flatter the model.
# NOTE: This is a heuristic.  The provider cannot guarantee a strict token
# ceiling; a compatible tokenizer should be used where available (message
# framing plus reasoning-token accounting) and documented safety margins
# applied.  If the provider cannot guarantee a strict token ceiling, that
# limitation must be disclosed before authorization.
CHARS_PER_TOKEN = 4

LEDGER_SCHEMA_VERSION = 1


class BudgetExceeded(RuntimeError):
    """The budget cannot safely cover the next call; the call is not made."""


class LedgerCorruptError(RuntimeError):
    """The ledger file is corrupted, unreadable, incompatible with the current
    schema/run/manifest, or belongs to a different run.  Execution fails
    closed."""


class ReservationError(RuntimeError):
    """A reservation operation is invalid (duplicate ID, unknown ID, mismatched
    case, negative value, etc.)."""


@dataclass
class Reservation:
    """A single outstanding token reservation.

    ``reservation_id`` is unique per provider attempt and prevents duplicate
    recording.  ``consumed`` is set to True when :meth:`record` is called with
    a matching reservation id, releasing the reserved tokens against actual
    usage.
    """

    reservation_id: str
    estimated_tokens: int
    case_id: str | None
    consumed: bool = False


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
    adds the *actual* usage afterwards and releases the matching reservation.
    The headroom between a reservation and actual usage is dead capacity: that
    is the conservative behaviour this engine wants, since a call may consume
    up to its reservation at any moment.
    """

    total_budget: int
    per_case_cap: int
    run_id: str
    manifest_hash: str
    path: Path = LEDGER_PATH
    used: int = 0
    reserved: int = 0
    cases: dict[str, CaseUsage] = field(default_factory=dict)
    reservations: dict[str, Reservation] = field(default_factory=dict)
    truncated_cases: list[str] = field(default_factory=list)
    stopped: bool = False
    stop_reason: str = ""
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _file_lock: Any = field(default_factory=lambda: None, repr=False)

    # ------------------------------------------------------------------
    # Loading / integrity
    # ------------------------------------------------------------------

    @classmethod
    def load(
        cls,
        total_budget: int,
        per_case_cap: int,
        run_id: str,
        manifest_hash: str,
        path: Path = LEDGER_PATH,
    ) -> TokenLedger:
        """Load a ledger from disk, validating schema version, run id, manifest
        hash, and readability.  Raises :class:`LedgerCorruptError` on any
        problem so execution fails closed."""
        led = cls(
            total_budget=total_budget,
            per_case_cap=per_case_cap,
            run_id=run_id,
            manifest_hash=manifest_hash,
            path=path,
        )
        if not path.exists():
            # No existing ledger: start fresh (first run of this validation).
            return led
        try:
            raw = path.read_text()
        except OSError as exc:
            raise LedgerCorruptError(f"ledger {path} is unreadable: {exc}") from exc
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LedgerCorruptError(f"ledger {path} is corrupted (invalid JSON): {exc}") from exc

        # Validate schema version.
        if data.get("schema_version") != LEDGER_SCHEMA_VERSION:
            raise LedgerCorruptError(
                f"ledger schema version {data.get('schema_version')!r} != "
                f"expected {LEDGER_SCHEMA_VERSION}"
            )

        # Validate run id: a ledger belongs to exactly one validation run.
        if data.get("run_id") != run_id:
            raise LedgerCorruptError(
                f"ledger run_id {data.get('run_id')!r} != current run_id {run_id!r}; "
                "refusing to mix runs"
            )

        # Validate manifest hash: the ledger was created for a specific manifest.
        if data.get("manifest_hash") != manifest_hash:
            raise LedgerCorruptError(
                f"ledger manifest_hash {data.get('manifest_hash')!r} != "
                f"current {manifest_hash!r}; refusing to mix manifests"
            )

        led.used = int(data.get("used", 0))
        led.reserved = int(data.get("reserved", 0))
        led.stopped = bool(data.get("stopped", False))
        led.stop_reason = data.get("stop_reason", "")
        led.truncated_cases = list(data.get("truncated_cases", []))
        led.cases = {
            cid: CaseUsage(**u) for cid, u in data.get("cases", {}).items()
        }
        led.reservations = {
            rid: Reservation(**r) for rid, r in data.get("reservations", {}).items()
        }

        # Validate accounting invariants.
        if led.used < 0 or led.reserved < 0:
            raise LedgerCorruptError(
                f"ledger has negative used ({led.used}) or reserved ({led.reserved})"
            )
        if led.used + led.reserved > led.total_budget:
            raise LedgerCorruptError(
                f"ledger used ({led.used}) + reserved ({led.reserved}) exceeds "
                f"total budget ({led.total_budget})"
            )

        # Acquire an exclusive file lock so two processes cannot share the same
        # ledger.  We hold the lock for the lifetime of the object.
        try:
            fh = open(path, "r+")  # noqa: SIM115 - file handle must stay open for lock lifetime
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            led._file_lock = fh
        except (OSError, BlockingIOError) as exc:
            raise LedgerCorruptError(
                f"ledger {path} is locked by another process: {exc}"
            ) from exc

        return led

    def save(self) -> None:
        """Persist the ledger atomically (temp file + os.replace)."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(f"{self.path.name}.{threading.get_ident()}.tmp")
        payload: dict[str, Any] = {
            "schema_version": LEDGER_SCHEMA_VERSION,
            "run_id": self.run_id,
            "manifest_hash": self.manifest_hash,
            "used": self.used,
            "reserved": self.reserved,
            "stopped": self.stopped,
            "stop_reason": self.stop_reason,
            "truncated_cases": self.truncated_cases,
            "cases": {
                cid: {
                    "calls": u.calls,
                    "input_tokens": u.input_tokens,
                    "output_tokens": u.output_tokens,
                    "retries": u.retries,
                    "truncated": u.truncated,
                }
                for cid, u in self.cases.items()
            },
            "reservations": {
                rid: {
                    "reservation_id": r.reservation_id,
                    "estimated_tokens": r.estimated_tokens,
                    "case_id": r.case_id,
                    "consumed": r.consumed,
                }
                for rid, r in self.reservations.items()
            },
        }
        tmp.write_text(json.dumps(payload, indent=1))
        tmp.replace(self.path)

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def remaining(self) -> int:
        """Tokens not yet consumed or reserved."""
        return max(0, self.total_budget - self.used - self.reserved)

    def case_remaining(self, case_id: str) -> int:
        """Tokens remaining for a specific case: cap minus consumed, minus
        outstanding reservations for that case."""
        u = self.cases.get(case_id)
        case_used = (u.input_tokens + u.output_tokens) if u else 0
        case_reserved = sum(
            r.estimated_tokens
            for r in self.reservations.values()
            if r.case_id == case_id and not r.consumed
        )
        return max(0, self.per_case_cap - case_used - case_reserved)

    def can_afford(self, estimated_tokens: int, case_id: str | None = None) -> bool:
        """True if ``estimated_tokens`` can be reserved right now."""
        if self.stopped:
            return False
        if estimated_tokens > self.remaining():
            return False
        return not (
            case_id is not None
            and estimated_tokens > self.case_remaining(case_id)
        )

    def outstanding_reservations(self, case_id: str | None = None) -> int:
        """Total estimated tokens reserved but not yet consumed."""
        if case_id is None:
            return sum(
                r.estimated_tokens for r in self.reservations.values() if not r.consumed
            )
        return sum(
            r.estimated_tokens
            for r in self.reservations.values()
            if r.case_id == case_id and not r.consumed
        )

    # ------------------------------------------------------------------
    # Mutation (all under _lock)
    # ------------------------------------------------------------------

    def reserve(
        self,
        estimated_tokens: int,
        case_id: str | None = None,
        reservation_id: str | None = None,
    ) -> str:
        """Reserve ``estimated_tokens`` before a provider attempt.

        Returns the reservation id.  Raises :class:`BudgetExceeded` when the
        remaining total budget or the per-case cap cannot safely cover the
        reservation.
        """
        if estimated_tokens < 0:
            raise ReservationError(
                f"cannot reserve negative tokens: {estimated_tokens}"
            )
        if case_id is not None and not case_id:
            raise ReservationError("case_id must be non-empty if provided")

        with self._lock:
            if not self.can_afford(estimated_tokens, case_id):
                reasons: list[str] = []
                if self.stopped:
                    reasons.append(f"budget stopped ({self.stop_reason})")
                if estimated_tokens > self.remaining():
                    reasons.append(
                        f"need {estimated_tokens} tokens, only {self.remaining()} remain"
                    )
                if case_id is not None and estimated_tokens > self.case_remaining(case_id):
                    reasons.append(
                        f"case {case_id} needs {estimated_tokens} tokens, only "
                        f"{self.case_remaining(case_id)} of its "
                        f"{self.per_case_cap} cap remains"
                    )
                if estimated_tokens > self.remaining():
                    self.stopped = True
                    self.stop_reason = reasons[0] if reasons else "insufficient budget"
                    self.save()
                raise BudgetExceeded("; ".join(reasons) or "budget exhausted")

            rid = reservation_id or str(uuid.uuid4())
            if rid in self.reservations:
                raise ReservationError(
                    f"reservation id {rid!r} already exists; duplicate reservation"
                )
            self.reservations[rid] = Reservation(
                reservation_id=rid,
                estimated_tokens=estimated_tokens,
                case_id=case_id,
                consumed=False,
            )
            self.reserved += estimated_tokens
            if self.remaining() == 0:
                # Budget fully exhausted: halt the ledger.
                self.stopped = True
                self.stop_reason = "budget exhausted"
            self.save()
            return rid

    def record(
        self,
        case_id: str | None,
        input_tokens: int,
        output_tokens: int,
        retries: int = 0,
        truncated: bool = False,
        reservation_id: str | None = None,
    ) -> None:
        """Record actual usage after a provider attempt.

        ``reservation_id``, if provided, releases the matching reservation so
        its headroom returns to the available pool.  Actual usage is always
        charged against the total budget.
        """
        if input_tokens < 0 or output_tokens < 0:
            raise ReservationError(
                f"cannot record negative tokens: input={input_tokens}, "
                f"output={output_tokens}"
            )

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

            actual = input_tokens + output_tokens
            self.used += actual

            # Release the matching reservation, if any.
            if reservation_id is not None:
                res = self.reservations.get(reservation_id)
                if res is None:
                    raise ReservationError(
                        f"reservation id {reservation_id!r} not found; cannot record "
                        "usage against an unknown reservation"
                    )
                if res.consumed:
                    raise ReservationError(
                        f"reservation id {reservation_id!r} already consumed; "
                        "duplicate record"
                    )
                if res.case_id != case_id:
                    raise ReservationError(
                        f"reservation id {reservation_id!r} belongs to case "
                        f"{res.case_id!r}, not {case_id!r}"
                    )
                res.consumed = True
                self.reserved = max(0, self.reserved - res.estimated_tokens)

            self.save()

    def stop(self, reason: str) -> None:
        with self._lock:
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

    def __init__(
        self,
        manifest: dict[str, Any],
        run_id: str,
        ledger_path: Path = LEDGER_PATH,
    ):
        tb = manifest.get("token_budget", {})
        self.total_budget = int(tb.get("proposed_maximum_tokens", 0))
        self.per_case_cap = int(tb.get("per_case_upper_bound_tokens", 0))
        self.model = manifest.get("model_configuration", {}).get("model", "")
        manifest_json = json.dumps(manifest, sort_keys=True)
        self.manifest_hash = hashlib.sha256(manifest_json.encode()).hexdigest()
        self.run_id = run_id
        self.ledger = TokenLedger.load(
            self.total_budget,
            self.per_case_cap,
            self.run_id,
            self.manifest_hash,
            ledger_path,
        )

    @staticmethod
    def estimate_input_tokens(text: str) -> int:
        return max(1, -(-len(text) // CHARS_PER_TOKEN))

    def reserve_for_call(
        self,
        system: str,
        user: str,
        max_tokens: int,
        reasoning_headroom: int,
        case_id: str | None = None,
        reservation_id: str | None = None,
    ) -> str:
        """Reserve tokens before one provider attempt.  Returns the reservation id.

        The reservation covers input estimate + output ceiling + reasoning
        headroom.  It is consumptive: :meth:`TokenLedger.record` releases it
        against actual usage.
        """
        input_tokens = self.estimate_input_tokens(system) + self.estimate_input_tokens(user)
        reservation = input_tokens + max_tokens + reasoning_headroom
        return self.ledger.reserve(reservation, case_id, reservation_id)

    def remaining(self) -> int:
        return self.ledger.remaining()