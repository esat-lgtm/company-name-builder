"""Tests for admin auth, honeypot and per-IP/email lead throttles."""
from __future__ import annotations

from datetime import datetime, timedelta

from tests.conftest import TEST_ADMIN_PASSWORD


def _create_package(client, admin_headers, **overrides):
    payload = {
        "company_name": overrides.get("company_name", "ABUSECO"),
        "legal_suffix": "s.r.o.",
        "domain_name": overrides.get("domain_name", "abuseco.sk"),
        "domain_status": "available",
        "category": "consulting",
        "style_tags": ["modern"],
        "price": "900",
        "status": "published",
        "risk_level": "low",
    }
    r = client.post("/api/admin/packages", json=payload, headers=admin_headers)
    assert r.status_code == 201, r.text
    return r.json()


# ----- admin auth -----

def test_admin_login_returns_jwt(client):
    r = client.post("/api/admin/login", json={"username": "admin", "password": TEST_ADMIN_PASSWORD})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    # JWT should authorise an admin request.
    r2 = client.get("/api/admin/packages", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert r2.status_code == 200


def test_admin_login_rejects_bad_password(client):
    r = client.post("/api/admin/login", json={"username": "admin", "password": "nope"})
    assert r.status_code == 401


def test_admin_endpoint_requires_valid_token(client):
    r = client.get("/api/admin/packages", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


# ----- honeypot -----

def test_honeypot_silently_drops_lead(client, admin_headers, db_session):
    pkg = _create_package(client, admin_headers, company_name="HONEYPOT", domain_name="honeypot.sk")
    before = _count_real_leads(db_session, pkg["id"])
    r = client.post("/api/public/leads", json={
        "package_id": pkg["id"],
        "name": "Bot",
        "email": "bot@example.com",
        "gdpr_consent": True,
        "website": "http://spam.example/",
    })
    assert r.status_code == 201      # bot thinks it worked
    after = _count_real_leads(db_session, pkg["id"])
    assert after == before            # but nothing was written


# ----- DB throttles -----

def test_per_ip_per_package_throttle(client, admin_headers, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.LEAD_PER_PACKAGE_LIMIT_PER_HOUR", 2)
    monkeypatch.setattr("app.core.config.settings.LEAD_RATE_LIMIT_PER_MIN", 100)
    monkeypatch.setattr("app.core.config.settings.LEAD_RATE_LIMIT_PER_HOUR", 1000)
    pkg = _create_package(client, admin_headers, company_name="THROTL", domain_name="throtl.sk")
    payload = {"package_id": pkg["id"], "name": "X", "email": "a@b.sk", "gdpr_consent": True}
    assert client.post("/api/public/leads", json=payload).status_code == 201
    assert client.post("/api/public/leads", json=payload).status_code == 201
    third = client.post("/api/public/leads", json=payload)
    assert third.status_code == 429


def _count_real_leads(db_session, package_id: int) -> int:
    from app.models.lead import Lead
    return db_session.query(Lead).filter(Lead.package_id == package_id, Lead.id != 0).count()
