from datetime import datetime

from sqlalchemy import JSON, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ngj.cases.models import now
from ngj.shared.db import Base


class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    side: Mapped[str]
    uploaded_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str]
    kind: Mapped[str]
    filename: Mapped[str]
    media_type: Mapped[str]
    size: Mapped[int]
    sha256: Mapped[str] = mapped_column(index=True)
    disclosed: Mapped[bool]  # False: visible to the submitting side only
    text: Mapped[str] = mapped_column(Text, default="")
    extracted: Mapped[dict] = mapped_column(JSON, default=dict)  # dates, amounts, pdf metadata, indicators
    scan_status: Mapped[str] = mapped_column(default="not_scanned")
    version_of: Mapped[int | None] = mapped_column(ForeignKey("evidence.id"))
    duplicate_of: Mapped[int | None] = mapped_column(ForeignKey("evidence.id"))
    other_side_stance: Mapped[str | None]  # admitted | disputed, set by the opposing side
    other_side_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=now)


class GraphNode(Base):
    __tablename__ = "graph_nodes"
    __table_args__ = (UniqueConstraint("case_id", "type", "ref"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    type: Mapped[str]
    ref: Mapped[str]  # stable id within its type, e.g. "evidence:12", "provision:881", "argument:A-1-2"
    label: Mapped[str] = mapped_column(Text)
    data: Mapped[dict] = mapped_column(JSON, default=dict)


class GraphEdge(Base):
    __tablename__ = "graph_edges"
    __table_args__ = (UniqueConstraint("case_id", "src", "dst", "relation"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    src: Mapped[int] = mapped_column(ForeignKey("graph_nodes.id", ondelete="CASCADE"))
    dst: Mapped[int] = mapped_column(ForeignKey("graph_nodes.id", ondelete="CASCADE"))
    relation: Mapped[str]
