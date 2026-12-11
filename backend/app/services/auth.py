"""Authentication business logic (kept out of the route handlers)."""
import hashlib
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User
from app.security.passwords import hash_password, verify_password
from app.security.tokens import (TokenError, create_access_token, create_refresh_token,
                                 create_token, decode_token)
from app.services import notification
from app.utils.cache import get_cache


class AuthError(Exception):
    pass


class EmailTaken(Exception):
    pass


def _norm(email: str) -> str:
    return email.strip().lower()


def register(db: Session, email: str, password: str, full_name: str) -> User:
    email = _norm(email)
    if db.scalar(select(User).where(User.email == email)):
        raise EmailTaken
    user = User(email=email, full_name=full_name.strip(), hashed_password=hash_password(password))
    db.add(user)
    db.commit()
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == _norm(email)))
    ok = verify_password(password, user.hashed_password if user else None)
    if not user or not ok or not user.is_active:
        raise AuthError("Incorrect email or password")
    return user


def issue_tokens(user: User) -> dict:
    return {"access_token": create_access_token(user.id), "refresh_token": create_refresh_token(user.id),
            "token_type": "bearer"}


def _deny(claims: dict) -> None:
    exp = claims["exp"]  # PyJWT returns the numeric timestamp
    exp_ts = exp.timestamp() if hasattr(exp, "timestamp") else float(exp)
    ttl = max(int(exp_ts - datetime.now(timezone.utc).timestamp()), 1)
    get_cache().set(f"deny:{claims['jti']}", 1, ttl)


def refresh(db: Session, refresh_token: str) -> dict:
    try:
        claims = decode_token(refresh_token, "refresh")
    except TokenError as exc:
        raise AuthError(str(exc)) from exc
    if get_cache().get(f"deny:{claims['jti']}"):
        raise AuthError("Token has been revoked")
    user = db.get(User, int(claims["sub"]))
    if not user or not user.is_active:
        raise AuthError("User not found")
    _deny(claims)  # rotate: each refresh token is single-use
    return issue_tokens(user)


def logout(refresh_token: str) -> None:
    try:
        claims = decode_token(refresh_token, "refresh")
    except TokenError:
        return
    _deny(claims)


def _pw_fingerprint(user: User) -> str:
    return hashlib.sha256(user.hashed_password.encode()).hexdigest()[:16]


def request_password_reset(db: Session, email: str) -> None:
    """Always returns normally so the endpoint cannot be used to discover accounts."""
    user = db.scalar(select(User).where(User.email == _norm(email)))
    if not user or not user.is_active:
        return
    token, _ = create_token(user.id, "reset", get_settings().reset_token_minutes, {"pf": _pw_fingerprint(user)})
    notification.send_password_reset(user.email, token)


def reset_password(db: Session, token: str, new_password: str) -> None:
    try:
        claims = decode_token(token, "reset")
    except TokenError as exc:
        raise AuthError(str(exc)) from exc
    user = db.get(User, int(claims["sub"]))
    # the fingerprint ties the token to the current password, so it works only once
    if not user or claims.get("pf") != _pw_fingerprint(user):
        raise AuthError("Invalid or expired token")
    user.hashed_password = hash_password(new_password)
    db.commit()
