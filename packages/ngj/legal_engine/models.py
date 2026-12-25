from datetime import date, datetime

from sqlalchemy import JSON, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ngj.shared.db import Base


class Act(Base):
    __tablename__ = "legal_acts"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(unique=True)
    source_act_id: Mapped[str]
    title: Mapped[str]
    act_number: Mapped[str | None]
    act_year: Mapped[int | None]
    enactment_date: Mapped[date | None]
    # Parsed only when the source gives one plain date; staged commencements stay None.
    commencement_date: Mapped[date | None]
    commencement_source_text: Mapped[str | None] = mapped_column(Text)
    repealed: Mapped[bool]
    territory: Mapped[str | None]
    legislative_history_html: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str]
    source_uuid: Mapped[str]
    retrieved_at: Mapped[datetime]
    pack_sha256: Mapped[str]

    provisions: Mapped[list["Provision"]] = relationship(back_populates="act", cascade="all, delete-orphan")


class Provision(Base):
    __tablename__ = "legal_provisions"
    __table_args__ = (UniqueConstraint("act_id", "source_uuid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    act_id: Mapped[int] = mapped_column(ForeignKey("legal_acts.id", ondelete="CASCADE"), index=True)
    number: Mapped[str | None] = mapped_column(index=True)
    order: Mapped[float]
    title: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    source_html: Mapped[str] = mapped_column(Text)
    source_url: Mapped[str]
    source_uuid: Mapped[str]
    sha256: Mapped[str]
    footnotes: Mapped[str] = mapped_column(Text, default="")       # as printed under the section at source
    amendments: Mapped[list] = mapped_column(JSON, default=list)   # parsed events; see legal_engine/amendments.py

    act: Mapped[Act] = relationship(back_populates="provisions")
