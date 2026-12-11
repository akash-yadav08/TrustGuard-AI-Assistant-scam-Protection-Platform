"""JWT creation and validation (access, refresh and password-reset tokens)."""
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.config import get_settings


class TokenError(Exception):
    pass


def create_token(subject: int | str, token_type: str, minutes: int, extra: dict | None = None) -> tuple[str, dict]:
    s = get_settings()
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(subject),
        "type": token_type,
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
        **(extra or {}),
    }
    return jwt.encode(claims, s.jwt_secret, algorithm=s.jwt_algorithm), claims


def create_access_token(user_id: int) -> str:
    return create_token(user_id, "access", get_settings().access_token_minutes)[0]


def create_refresh_token(user_id: int) -> str:
    return create_token(user_id, "refresh", get_settings().refresh_token_days * 24 * 60)[0]


def decode_token(token: str, expected_type: str) -> dict:
    s = get_settings()
    try:
        claims = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise TokenError("Invalid or expired token") from exc
    if claims.get("type") != expected_type:
        raise TokenError("Wrong token type")
    return claims
