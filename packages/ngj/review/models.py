from datetime import datetime

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from ngj.cases.models import now
from ngj.shared.db import Base

TARGETS = {"holding", "treatment", "judgment", "provision", "replay_packet", "finding", "citation", "argument"}
VERDICTS = {"approved", "disputed", "corrected", "needs_more_work"}


class Review(Base):
    """One reviewer's recorded view of one item. Reviews are never edited: a new one supersedes
    the old, so the history stays. The reviewer's qualification is whatever they declared; the
    system does not verify it and says so wherever a review is shown."""
    __tablename__ = "reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    target_type: Mapped[str] = mapped_column(index=True)
    target_id: Mapped[str] = mapped_column(index=True)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    declared_qualification: Mapped[str] = mapped_column(Text)
    verdict: Mapped[str]
    note: Mapped[str] = mapped_column(Text, default="")
    correction: Mapped[str] = mapped_column(Text, default="")
    supersedes_id: Mapped[int | None] = mapped_column(ForeignKey("reviews.id"))
    created_at: Mapped[datetime] = mapped_column(default=now)
