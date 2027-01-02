"""Case packets presented to models.

Benchmark case files (benchmarks/judge_cases_*/*.json) carry file names and an
``expected`` field whose suffixes (``-a``, ``-b``, ``-both``, ``-insufficient``)
look like outcome labels. Those identifiers and expected answers belong to the
evaluation layer only: they are used to load a case and to score its result, and
they must never reach a model.

A :class:`CasePacket` is the model-facing serialization of a case:

* ``packet_id`` is an opaque, randomized identifier (a UUID4 hex string) that
  has no relationship to the case file name or to any expected answer;
* the only text a model sees is title, summary, party submissions and evidence
  — the disputed record itself;
* evaluation-only fields (expected direction, source file name, case number in
  a benchmark index) live outside the packet and are never serialized to a
  model prompt.

Build one with :func:`from_case` from a database case row; evaluation code
keeps the real case id and the expected answer in its own result rows, never in
the packet.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CasePacket:
    """Model-facing view of one dispute.  No evaluation labels, no case ids."""

    packet_id: str
    title: str
    summary: str
    state: str | None
    dispute_date: str | None
    amount_claimed: str | None
    statements: dict[str, dict[str, str]] = field(default_factory=dict)  # side -> {statement, relief_sought}
    evidence: list[dict[str, Any]] = field(default_factory=list)  # {title, kind, stance, text}

    @property
    def id(self) -> str:
        """Opaque packet identifier.  Not a case number, not a benchmark file name."""
        return self.packet_id

    def model_context(self) -> str:
        """The complete text given to a model for this case: title, summary and
        the parties' submissions and evidence.  Contains no identifier and no
        expected answer."""
        parts: list[str] = []
        if self.title:
            parts.append(f"Case title: {self.title}")
        if self.summary:
            parts.append(f"Case summary: {self.summary}")
        if self.dispute_date:
            parts.append(f"Dispute date: {self.dispute_date}")
        if self.amount_claimed:
            parts.append(f"Amount claimed: {self.amount_claimed}")
        for side in ("A", "B"):
            s = self.statements.get(side, {})
            if s.get("statement"):
                parts.append(f"Party {side} states: {s['statement']}")
            if s.get("relief_sought"):
                parts.append(f"Party {side} seeks: {s['relief_sought']}")
        for e in self.evidence:
            parts.append(f"Evidence ({e.get('kind', 'document')}, {e.get('stance', 'stance not recorded')}): {e.get('title', '')}. {e.get('text', '')}")
        return "\n".join(parts)

    def eval_exposed(self) -> dict[str, Any]:
        """Always empty: the packet deliberately exposes nothing to evaluation."""
        return {}


def from_case(session: Any, case: Any, *, expected: str | None = None, source_file: str | None = None) -> CasePacket:
    """Build a packet from a database case row.

    ``expected`` and ``source_file`` are accepted only so callers can be audited
    for passing them in; they are never stored on the packet and never reach a
    model."""
    del expected, source_file  # evaluation-only; deliberately not part of the packet
    from sqlalchemy import select
    from sqlalchemy.exc import SQLAlchemyError

    statements: dict[str, dict[str, str]] = {}
    try:
        from ngj.cases.models import Submission
        rows = session.scalars(select(Submission).where(Submission.case_id == case.id))
        for sub in rows:
            statements[sub.side] = {"statement": sub.statement or "", "relief_sought": sub.relief_sought or ""}
    except SQLAlchemyError:
        statements = {}
    evidence = []
    try:
        from ngj.evidence_engine.models import Evidence
        rows = session.scalars(
            select(Evidence).where(Evidence.case_id == case.id).where(Evidence.disclosed.is_(True))
        )
        for e in rows:
            evidence.append({"title": e.title or "", "kind": e.kind or "document",
                             "stance": e.other_side_stance or "not disclosed", "text": e.text or ""})
    except SQLAlchemyError:
        evidence = []
    return CasePacket(
        packet_id=f"ngj-{uuid.uuid4().hex[:24]}",
        title=case.title or "",
        summary=case.summary or "",
        state=getattr(case, "state", None),
        dispute_date=case.dispute_date.isoformat() if getattr(case, "dispute_date", None) else None,
        amount_claimed=str(case.amount_claimed) if getattr(case, "amount_claimed", None) is not None else None,
        statements=statements,
        evidence=evidence,
    )


def canary_for(expected_direction: str) -> str:
    """A canary string derived from an expected answer, used by leakage tests.

    The canary must never appear in any model-visible text: if it does, an
    expected answer has leaked into a prompt.
    """
    return f"__ngj_canary_{expected_direction or 'unknown'}__"


def assert_no_leakage(model_visible_text: str, canaries: list[str]) -> list[str]:
    """Return the canary strings found inside model-visible text (empty = clean)."""
    found = [c for c in canaries if c and c in model_visible_text]
    return sorted(found)
