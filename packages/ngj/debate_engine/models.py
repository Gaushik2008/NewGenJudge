from datetime import datetime

from sqlalchemy import JSON, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ngj.cases.models import new_id, now
from ngj.shared.db import Base


class Proceeding(Base):
    __tablename__ = "proceedings"
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(default="trial")  # trial | reverse | replay | what_if | reconsideration
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("proceedings.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(default="queued")
    stage: Mapped[str] = mapped_column(default="intake")
    state: Mapped[dict] = mapped_column(JSON, default=dict)  # checkpoint: every stage's output
    options: Mapped[dict] = mapped_column(JSON, default=dict)
    tokens_used: Mapped[int] = mapped_column(default=0)
    error: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(default="")
    model: Mapped[str] = mapped_column(default="")
    started_by: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(default=now)
    updated_at: Mapped[datetime] = mapped_column(default=now)


class ProceedingEvent(Base):
    __tablename__ = "proceeding_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    proceeding_id: Mapped[str] = mapped_column(ForeignKey("proceedings.id", ondelete="CASCADE"), index=True)
    type: Mapped[str]
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    at: Mapped[datetime] = mapped_column(default=now)


class Argument(Base):
    __tablename__ = "arguments"
    __table_args__ = (UniqueConstraint("proceeding_id", "ref"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    proceeding_id: Mapped[str] = mapped_column(ForeignKey("proceedings.id", ondelete="CASCADE"), index=True)
    case_id: Mapped[str] = mapped_column(index=True)
    ref: Mapped[str]  # e.g. A-open-1, B-chal-2-1, A-reb-2-3
    agent: Mapped[str]
    side: Mapped[str]
    stage: Mapped[str]
    round: Mapped[int] = mapped_column(default=0)
    kind: Mapped[str]  # opening | challenge | rebuttal
    issue_id: Mapped[str]
    claim: Mapped[str] = mapped_column(Text)
    basis: Mapped[str]
    refs: Mapped[dict] = mapped_column(JSON)  # evidence_ids, opposing_evidence_ids, statutes, judgments
    responds_to: Mapped[str | None]
    ground: Mapped[str | None]
    outcome: Mapped[str | None]
    reasoning: Mapped[str] = mapped_column(Text)
    weaknesses: Mapped[list] = mapped_column(JSON, default=list)
    uncertainty: Mapped[str]
    verification: Mapped[str]  # verified | downgraded
    model: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=now)
