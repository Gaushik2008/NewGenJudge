from datetime import date, datetime

from sqlalchemy import JSON, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ngj.shared.db import Base


class Judgment(Base):
    __tablename__ = "judgments"
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(unique=True)
    title: Mapped[str] = mapped_column(Text)
    petitioner: Mapped[str | None] = mapped_column(Text)
    respondent: Mapped[str | None] = mapped_column(Text)
    citation: Mapped[str | None] = mapped_column(index=True)
    neutral_citation: Mapped[str | None] = mapped_column(index=True)
    cnr: Mapped[str | None]
    court: Mapped[str]
    decision_date: Mapped[date]
    disposal_nature: Mapped[str | None]
    bench: Mapped[list] = mapped_column(JSON)
    bench_strength: Mapped[int | None]  # None = coram line not recognised; treat as unknown
    seed_topic: Mapped[str | None]
    source: Mapped[dict] = mapped_column(JSON)
    pdf_sha256: Mapped[str]
    verification_status: Mapped[str]
    treatment_mentions: Mapped[list] = mapped_column(JSON, default=list)
    retrieved_at: Mapped[datetime]
    pack_sha256: Mapped[str]

    pages: Mapped[list["JudgmentPage"]] = relationship(back_populates="judgment", cascade="all, delete-orphan",
                                                      order_by="JudgmentPage.scr_page")


class JudgmentPage(Base):
    __tablename__ = "judgment_pages"
    id: Mapped[int] = mapped_column(primary_key=True)
    judgment_id: Mapped[int] = mapped_column(ForeignKey("judgments.id", ondelete="CASCADE"), index=True)
    scr_page: Mapped[int]  # page in the Supreme Court Reports volume: the pinpoint citation
    text: Mapped[str] = mapped_column(Text)

    judgment: Mapped[Judgment] = relationship(back_populates="pages")


class JudgmentLink(Base):
    """Citation-graph edge: `citing` mentions reporter citation `cited_citation` on `scr_page`."""
    __tablename__ = "judgment_links"
    id: Mapped[int] = mapped_column(primary_key=True)
    citing_id: Mapped[int] = mapped_column(ForeignKey("judgments.id", ondelete="CASCADE"), index=True)
    cited_citation: Mapped[str] = mapped_column(index=True)
    cited_id: Mapped[int | None] = mapped_column(ForeignKey("judgments.id", ondelete="SET NULL"))
    scr_page: Mapped[int]
