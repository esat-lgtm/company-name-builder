from decimal import Decimal


def _create_payload(**overrides):
    base = {
        "company_name": "TESTORA",
        "legal_suffix": "s.r.o.",
        "domain_name": "testora.sk",
        "domain_status": "available",
        "category": "consulting",
        "style_tags": ["modern"],
        "target_industries": ["consulting"],
        "price": "1000",
        "status": "published",
        "risk_level": "low",
    }
    base.update(overrides)
    return base


def test_create_and_get_package(client, admin_headers):
    r = client.post("/api/admin/packages", json=_create_payload(), headers=admin_headers)
    assert r.status_code == 201, r.text
    pkg = r.json()
    assert pkg["score"] is not None
    assert pkg["recommended_price"] is not None
    assert pkg["recommended_action"]

    slug = pkg["slug"]
    # Slug must be the canonical "<name>-sro" form, not "<name>-s-r-o".
    # See packages._build_slug — dots in the legal suffix are stripped
    # before slugify so "s.r.o." → "sro".
    assert slug == "testora-sro", f"expected 'testora-sro', got {slug!r}"
    r2 = client.get(f"/api/public/packages/{slug}")
    assert r2.status_code == 200
    assert r2.json()["company_name"] == "TESTORA"


def test_admin_requires_auth(client):
    r = client.post("/api/admin/packages", json=_create_payload())
    assert r.status_code == 401


def test_public_endpoint_hides_drafts(client, admin_headers):
    r = client.post("/api/admin/packages", json=_create_payload(status="draft", company_name="HIDDEN", domain_name="hidden.sk"), headers=admin_headers)
    assert r.status_code == 201
    listing = client.get("/api/public/packages").json()
    assert all(p["company_name"] != "HIDDEN" for p in listing)


def test_public_rendering_returns_required_fields(client, admin_headers):
    client.post("/api/admin/packages", json=_create_payload(), headers=admin_headers)
    # The canonical slug is now strict — "<name>-sro", not "<name>-s-r-o".
    r = client.get("/api/public/packages/testora-sro")
    assert r.status_code == 200
    data = r.json()
    for field in ("company_name", "domain_name", "price", "score", "color_palette"):
        assert field in data
