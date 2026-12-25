from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ngj.cases.models import SessionToken, User, now
from ngj.security import audit
from ngj.security.auth import RateLimit, check_password, current_user, hash_password, issue_token, token_hash
from ngj.shared.db import get_session

router = APIRouter(prefix="/auth", tags=["accounts"])
_limit = RateLimit(limit=10, window_seconds=60)


class Register(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=10, max_length=200)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=200)


def _user(u: User) -> dict:
    return {"id": u.id, "email": u.email, "display_name": u.display_name, "is_admin": u.is_admin}


@router.post("/register", status_code=201, dependencies=[Depends(_limit)])
def register(body: Register, session: Session = Depends(get_session)):
    email = body.email.lower()
    if session.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists")
    user = User(email=email, display_name=body.display_name.strip(), password_hash=hash_password(body.password))
    session.add(user)
    session.flush()
    token = issue_token(session, user)
    audit.record(session, "user.registered", actor_id=user.id)
    session.commit()
    return {"token": token, "user": _user(user)}


@router.post("/login", dependencies=[Depends(_limit)])
def login(body: Login, session: Session = Depends(get_session)):
    user = session.scalar(select(User).where(User.email == body.email.lower(), User.deleted_at.is_(None)))
    # Same message either way so the endpoint does not reveal which emails have accounts.
    if user is None or not check_password(user.password_hash, body.password):
        raise HTTPException(401, "Email or password is incorrect")
    token = issue_token(session, user)
    audit.record(session, "user.signed_in", actor_id=user.id)
    session.commit()
    return {"token": token, "user": _user(user)}


@router.post("/logout", status_code=204)
def logout(authorization: str = Header(), user: User = Depends(current_user), session: Session = Depends(get_session)):
    session.execute(update(SessionToken).where(SessionToken.token_hash == token_hash(authorization[7:]))
                    .values(revoked_at=now()))
    session.commit()


@router.get("/me")
def me(user: User = Depends(current_user)):
    return _user(user)


@router.delete("/me", status_code=204)
def delete_account(user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Closes the account: personal details are erased and every session is revoked. Case
    records the user was party to remain until the case itself is deleted, because the other
    party has an interest in them."""
    session.execute(update(SessionToken).where(SessionToken.user_id == user.id).values(revoked_at=now()))
    user.email, user.display_name = f"deleted-{user.id}@deleted.invalid", "Deleted user"
    user.password_hash, user.deleted_at = "!", now()
    audit.record(session, "user.deleted", actor_id=user.id)
    session.commit()
