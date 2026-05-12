"""Rate limiter.

In production we use Redis as the storage backend so limits survive restarts
and work across multiple uvicorn workers / instances. In tests (where the
Redis URL points to a non-existent host) slowapi gracefully falls back to
in-memory storage on connection errors, which is what we want.
"""
from __future__ import annotations

from slowapi import Limiter

from app.core.config import settings
from app.core.ip import client_ip


def _key(request) -> str:
    return client_ip(request)


limiter = Limiter(
    key_func=_key,
    storage_uri=settings.REDIS_URL or "memory://",
    default_limits=[],
    # We intentionally don't expose X-RateLimit-* headers. Enabling them
    # requires every rate-limited route to accept a `response: Response`
    # parameter for slowapi to inject headers into — extra surface area
    # we don't need for the MVP.
    headers_enabled=False,
)


# Public lead form limits.
LEAD_PER_MIN = f"{settings.LEAD_RATE_LIMIT_PER_MIN}/minute"
LEAD_PER_HOUR = f"{settings.LEAD_RATE_LIMIT_PER_HOUR}/hour"
LEAD_LIMIT = LEAD_PER_MIN  # back-compat alias
