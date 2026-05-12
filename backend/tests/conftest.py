"""Test fixtures.

Uses an in-memory SQLite DB so tests are hermetic. SQLAlchemy's generic JSON
type works on SQLite, and the Postgres-only JSONB variant is silently
ignored. Alembic isn't run — tables come straight from `Base.metadata`.

The rate limiter uses `memory://` in tests so we never need to touch Redis,
and we set a fixed `ADMIN_API_TOKEN` so existing tests can authenticate
without going through the login endpoint.
"""
from __future__ import annotations

import os

# Env must be set before the first import of `app.*` so that `Settings`
# picks up the test values. We use FORCE-assignment (not setdefault) because
# `docker compose exec backend pytest` runs with the production `.env`
# already loaded into the process environment — a setdefault would be a
# silent no-op and tests would fail with the wrong admin token, the wrong
# secret, or against the real Postgres DB. Tests must be hermetic regardless
# of what the host or container env says.
os.environ["ADMIN_API_TOKEN"] = "test-admin-token-1234567890ab"
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["REDIS_URL"] = "memory://"
os.environ["ENVIRONMENT"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key-do-not-use-in-prod"
# slowapi memory storage doesn't reset between tests in the same process.
# Bump the per-IP limits so honest tests aren't tripped by their neighbours;
# the DB-level per-package throttle is still tested separately.
os.environ["LEAD_RATE_LIMIT_PER_MIN"] = "1000"
os.environ["LEAD_RATE_LIMIT_PER_HOUR"] = "10000"
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import db as core_db
from app.core.auth import hash_password
from app.core.config import settings as app_settings
from app.core.db import Base
from app.main import create_app


# Generate the bcrypt hash at runtime so we never store a fixed bcrypt
# string in the repo and never risk one going stale.
TEST_ADMIN_PASSWORD = "test-pass-1234"
app_settings.ADMIN_PASSWORD_HASH = hash_password(TEST_ADMIN_PASSWORD)


@pytest.fixture(scope="function")
def engine():
    eng = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    import app.models  # noqa: F401  (register models)
    Base.metadata.create_all(eng)
    return eng


@pytest.fixture(scope="function")
def db_session(engine):
    SessionTesting = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    core_db.engine = engine
    core_db.SessionLocal = SessionTesting
    session = SessionTesting()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_session):
    app = create_app()

    def _get_db():
        try:
            yield db_session
        finally:
            pass

    from app.core.db import get_db
    app.dependency_overrides[get_db] = _get_db
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def admin_headers():
    # Uses the static ADMIN_API_TOKEN seam, which is exactly what we
    # recommend for CI/automation in production too.
    return {"Authorization": "Bearer test-admin-token-1234567890ab"}
