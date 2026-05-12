def _create_package(client, admin_headers, **overrides):
    payload = {
        "company_name": overrides.get("company_name", "LEADCO"),
        "legal_suffix": "s.r.o.",
        "domain_name": overrides.get("domain_name", "leadco.sk"),
        "domain_status": "available",
        "category": "consulting",
        "style_tags": ["modern"],
        "price": "900",
        "status": overrides.get("status", "published"),
        "risk_level": "low",
    }
    r = client.post("/api/admin/packages", json=payload, headers=admin_headers)
    assert r.status_code == 201
    return r.json()


def test_submit_lead_happy_path(client, admin_headers):
    pkg = _create_package(client, admin_headers)
    r = client.post("/api/public/leads", json={
        "package_id": pkg["id"],
        "name": "Jan Novak",
        "email": "jan@example.sk",
        "phone": "+421900000000",
        "message": "Mam zaujem",
        "gdpr_consent": True,
    })
    assert r.status_code == 201, r.text
    lead = r.json()
    assert lead["status"] == "new"
    assert lead["package_id"] == pkg["id"]


def test_lead_requires_gdpr_consent(client, admin_headers):
    pkg = _create_package(client, admin_headers)
    r = client.post("/api/public/leads", json={
        "package_id": pkg["id"],
        "name": "Jan",
        "email": "jan@example.sk",
        "gdpr_consent": False,
    })
    assert r.status_code in (400, 422)


def test_lead_blocked_when_package_sold(client, admin_headers):
    pkg = _create_package(client, admin_headers, company_name="SOLDCO", domain_name="soldco.sk")
    # Move to sold
    r = client.patch(f"/api/admin/packages/{pkg['id']}", json={"status": "sold"}, headers=admin_headers)
    assert r.status_code == 200
    # Lead must be refused
    r = client.post("/api/public/leads", json={
        "package_id": pkg["id"],
        "name": "Jan", "email": "jan@example.sk", "gdpr_consent": True,
    })
    assert r.status_code == 409


import pytest


@pytest.mark.parametrize("blocked_status", ["sold", "reserved", "draft", "paused"])
def test_lead_blocked_for_non_published_statuses(client, admin_headers, blocked_status):
    """The public lead endpoint accepts inquiries only for `published`.

    This test enumerates every non-published status to keep the API and
    the public detail page in sync — the page's `blocked` flag covers
    sold + reserved; the API also blocks draft + paused.
    """
    pkg = _create_package(
        client, admin_headers,
        company_name=f"X{blocked_status.upper()}",
        domain_name=f"x{blocked_status}.sk",
    )
    r = client.patch(
        f"/api/admin/packages/{pkg['id']}",
        json={"status": blocked_status},
        headers=admin_headers,
    )
    assert r.status_code == 200
    r = client.post("/api/public/leads", json={
        "package_id": pkg["id"],
        "name": "Jan", "email": f"jan-{blocked_status}@example.sk", "gdpr_consent": True,
    })
    assert r.status_code == 409, (
        f"Expected 409 when status={blocked_status!r}, got {r.status_code}: {r.text}"
    )


def test_status_kill_switch_archives_open_leads(client, admin_headers):
    pkg = _create_package(client, admin_headers, company_name="KILLCO", domain_name="killco.sk")
    r = client.post("/api/public/leads", json={
        "package_id": pkg["id"],
        "name": "Jan", "email": "jan@example.sk", "gdpr_consent": True,
    })
    assert r.status_code == 201
    client.patch(f"/api/admin/packages/{pkg['id']}", json={"status": "sold"}, headers=admin_headers)
    leads = client.get(f"/api/admin/leads?package_id={pkg['id']}", headers=admin_headers).json()
    assert leads and all(l["archived"] for l in leads)
