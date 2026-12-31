"""Admin authentication primitives.

Supports two credential modes, in order of preference:

1. Username + bcrypt-hashed password → returns a short-lived JWT (the
   normal flow used by the admin UI).
2. Optional static `ADMIN_API_TOKEN` for CI / automation. When set, callers
   can pass the raw token as a Bearer header. Useful for tests and one-off
   scripts; disabled by default in production unless set explicitly.
"""
from __future__ import annotations

import time
from typing import Optional

import jwt
from passlib.context import CryptContext

from app.core.config import settings


_pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return _pwd_ctx.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    if not hashed:
        return False
    try:
        return _pwd_ctx.verify(plain, hashed)
    except Exception:
        return False


def create_access_token(*, subject: str) -> str:
    now = int(time.time())
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + settings.JWT_EXPIRE_MINUTES * 60,
        "role": "admin",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALG)


def decode_access_token(token: str) -> Optional[dict]:
    try:
        claims = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALG],
            options={"require": ["sub", "exp", "iat", "role"]},
        )
    except jwt.InvalidTokenError:
        return None
    if not isinstance(claims["sub"], str) or not claims["sub"].strip():
        return None
    return claims


def authenticate_admin(username: str, password: str) -> Optional[str]:
    """Return the username if credentials match, else None."""
    if not settings.ADMIN_PASSWORD_HASH or username != settings.ADMIN_USERNAME:
        return None
    if verify_password(password, settings.ADMIN_PASSWORD_HASH):
        return username
    return None
