"""Regression tests for the admin token issuer and decoder."""
import time

import jwt
import pytest

from app.core.auth import create_access_token, decode_access_token
from app.core.config import settings


def test_access_token_round_trip():
    token = create_access_token(subject="admin-test")
    claims = decode_access_token(token)
    assert claims is not None
    assert claims["sub"] == "admin-test"
    assert claims["role"] == "admin"
    assert claims["exp"] - claims["iat"] == settings.JWT_EXPIRE_MINUTES * 60


def test_expired_access_token_is_rejected():
    now = int(time.time())
    token = jwt.encode(
        {"sub": "admin-test", "role": "admin", "iat": now - 120, "exp": now - 60},
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALG,
    )
    assert decode_access_token(token) is None


def test_token_from_another_signing_key_is_rejected(monkeypatch):
    token = create_access_token(subject="admin-test")
    monkeypatch.setattr(settings, "SECRET_KEY", "another-unit-test-key-not-for-production")
    assert decode_access_token(token) is None


@pytest.mark.parametrize("value", ["", "invalid-token"])
def test_invalid_input_returns_none(value):
    assert decode_access_token(value) is None


@pytest.mark.parametrize("missing", ["sub", "exp", "iat", "role"])
def test_incomplete_admin_token_is_rejected(missing):
    now = int(time.time())
    claims = {"sub": "admin-test", "role": "admin", "iat": now, "exp": now + 60}
    del claims[missing]
    token = jwt.encode(claims, settings.SECRET_KEY, algorithm=settings.JWT_ALG)
    assert decode_access_token(token) is None


def test_empty_subject_is_rejected():
    assert decode_access_token(create_access_token(subject=" ")) is None
