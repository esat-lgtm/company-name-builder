"""Admin login endpoint.

Note: this module intentionally does NOT use `from __future__ import
annotations`. FastAPI relies on `typing.get_type_hints()` to resolve
parameter annotations of route handlers, and that lookup uses the
function's `__globals__`. When `slowapi.Limiter.limit` wraps the
handler via `functools.wraps`, `__globals__` ends up pointing at
slowapi's module — where neither `LoginRequest` nor `TokenResponse`
exist — so a stringified annotation can no longer be resolved.
Keeping the annotations as real class references avoids the lookup.
"""
import logging

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.core.auth import authenticate_admin, create_access_token
from app.core.config import settings
from app.core.rate_limit import limiter


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["admin-auth"])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.post("/login", response_model=TokenResponse)
@limiter.limit(settings.ADMIN_LOGIN_RATE_LIMIT)
def login(request: Request, payload: LoginRequest):
    user = authenticate_admin(payload.username, payload.password)
    if not user:
        # Don't reveal which field was wrong.
        logger.warning("admin login failed for user=%r", payload.username)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token(subject=user)
    return TokenResponse(access_token=token, expires_in=settings.JWT_EXPIRE_MINUTES * 60)
