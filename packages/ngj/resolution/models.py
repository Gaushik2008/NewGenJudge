from datetime import datetime
from decimal import Decimal

from sqlalchemy import JSON, ForeignKey, Numeric, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ngj.cases.models import now
from ngj.shared.db import Base


class CaseCalculation(Base):
    __tablename__ = "case_calculations"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=now)


class Settlement(Base):
    __tablename__ = "settlements"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    proposed_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str]
    terms: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    status: Mapped[str] = mapped_column(default="proposed")  # proposed | accepted | rejected | withdrawn
    approvals: Mapped[dict] = mapped_column(JSON, default=dict)  # side -> {user_id, at}
    obligations: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(default=now)


class SettlementRange(Base):
    """A party's private limit: the least A would accept, the most B would pay. Never shown to
    anyone else and never given to any agent; only the yes/no overlap is revealed."""
    __tablename__ = "settlement_ranges"
    __table_args__ = (UniqueConstraint("case_id", "side"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    side: Mapped[str]
    amount: Mapped[Decimal] = mapped_column(Numeric(16, 2))
    set_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
