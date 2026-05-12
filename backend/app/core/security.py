"""Admin auth dependency for FastAPI routes.

Accepts either:
  - a JWT (`Authorization: Bearer <jwt>`) issued by /api/admin/login, or
  - the static `ADMIN_API_TOKEN`, if set (for CI / automation).

Failures are logged at WARNING and return 401 without leaking which mode
failed.
"""
from __future__ import annotations

import logging

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.auth import decode_access_token
from app.core.config import settings


logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


def require_admin(creds: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> str:
    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin auth required")

    token = creds.credentials.strip()

    # API-token fast path (constant-time compare).
    if settings.ADMIN_API_TOKEN:
        if _constant_time_eq(token, settings.ADMIN_API_TOKEN):
            return settings.ADMIN_USERNAME

    payload = decode_access_token(token)
    if payload and payload.get("role") == "admin":
        return str(payload.get("sub") or settings.ADMIN_USERNAME)

    logger.warning("admin auth failed (token prefix=%s…)", token[:6])
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


def _constant_time_eq(a: str, b: str) -> bool:
    if len(a) != len(b):
        return False
    result = 0
    for x, y in zip(a.encode(), b.encode()):
        result |= x ^ y
    return result == 0
