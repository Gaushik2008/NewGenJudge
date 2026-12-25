import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import JSON, ForeignKey, Numeric, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ngj.shared.db import Base


def now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)  # stored naive-UTC so SQLite and Postgres agree


def new_id() -> str:
    return uuid.uuid4().hex


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(unique=True)
    display_name: Mapped[str]
    password_hash: Mapped[str]
    is_admin: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=now)
    # Self-declared (e.g. 'Advocate, enrolled Tamil Nadu 2012'). Never verified by the system.
    reviewer_declaration: Mapped[str | None] = mapped_column(Text)
    deleted_at: Mapped[datetime | None]


class SessionToken(Base):
    __tablename__ = "session_tokens"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(unique=True)
    expires_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]


class Case(Base):
    __tablename__ = "cases"
    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    title: Mapped[str]
    summary: Mapped[str] = mapped_column(Text)
    category: Mapped[str]
    scope_status: Mapped[str]
    scope_reasons: Mapped[list] = mapped_column(JSON)
    state: Mapped[str | None]  # Indian State/UT the dispute is connected with
    dispute_date: Mapped[date | None]
    amount_claimed: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    status: Mapped[str] = mapped_column(default="registered")
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(default=now)
    deletion_requested_by: Mapped[list] = mapped_column(JSON, default=list)

    members: Mapped[list["CaseMember"]] = relationship(back_populates="case", cascade="all, delete-orphan")


class CaseMember(Base):
    __tablename__ = "case_members"
    __table_args__ = (UniqueConstraint("case_id", "user_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    role: Mapped[str]
    joined_at: Mapped[datetime] = mapped_column(default=now)
    consent_at: Mapped[datetime | None]
    external_ai_consent: Mapped[bool] = mapped_column(default=False)
    revoked_at: Mapped[datetime | None]

    case: Mapped[Case] = relationship(back_populates="members")
    user: Mapped[User] = relationship()


class Invitation(Base):
    __tablename__ = "invitations"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    email: Mapped[str]
    role: Mapped[str]
    token_hash: Mapped[str] = mapped_column(unique=True)
    invited_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime]
    accepted_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]


class Submission(Base):
    __tablename__ = "submissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    side: Mapped[str]  # A | B
    author_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    statement: Mapped[str] = mapped_column(Text)
    relief_sought: Mapped[str] = mapped_column(Text, default="")
    confidential: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=now)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[str | None] = mapped_column(index=True)  # no FK: the trail outlives a deleted case
    actor_id: Mapped[str | None]
    type: Mapped[str]
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=now)
    prev_hash: Mapped[str]
    hash: Mapped[str]
