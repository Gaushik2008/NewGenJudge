import hashlib
import secrets
import time
from collections import defaultdict, deque
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.cases.models import CaseMember, SessionToken, User, now
from ngj.shared.db import get_session

_hasher = PasswordHasher()
SESSION_LIFETIME = timedelta(hours=12)

SIDE_OF_ROLE = {"party_a": "A", "representative_a": "A", "lawyer_a": "A",
                "party_b": "B", "representative_b": "B", "lawyer_b": "B",
                "mediator": None, "reviewer": None}


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def check_password(stored: str, password: str) -> bool:
    try:
        return _hasher.verify(stored, password)
    except VerifyMismatchError:
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def issue_token(session: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    session.add(SessionToken(user_id=user.id, token_hash=token_hash(token), expires_at=now() + SESSION_LIFETIME))
    return token


def current_user(authorization: str | None = Header(None), session: Session = Depends(get_session)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in required")
    row = session.scalar(select(SessionToken).where(
        SessionToken.token_hash == token_hash(authorization[7:]), SessionToken.revoked_at.is_(None),
        SessionToken.expires_at > now()))
    user = session.get(User, row.user_id) if row else None
    if user is None or user.deleted_at is not None:
        raise HTTPException(401, "Sign in required")
    return user


def membership(session: Session, case_id: str, user: User, roles: set[str] | None = None) -> CaseMember:
    """The caller's active membership of the case. A non-member gets 404, never 403, so the
    API does not confirm that someone else's case exists."""
    member = session.scalar(select(CaseMember).where(
        CaseMember.case_id == case_id, CaseMember.user_id == user.id, CaseMember.revoked_at.is_(None)))
    if member is None:
        raise HTTPException(404, "Case not found")
    if roles is not None and member.role not in roles:
        raise HTTPException(403, "Your role on this case does not allow that")
    return member


class RateLimit:
    """shortcut: per-process sliding window; put Redis behind this when running several workers."""

    def __init__(self, limit: int, window_seconds: int):
        self.limit, self.window = limit, window_seconds
        self.hits: dict[str, deque] = defaultdict(deque)

    def __call__(self, request: Request) -> None:
        key = f"{request.url.path}:{request.client.host if request.client else 'unknown'}"
        q, t = self.hits[key], time.monotonic()
        while q and t - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise HTTPException(429, "Too many attempts; try again shortly")
        q.append(t)
