import os

from app.services.pdf_generator import build_pdf
from app.services.risk import default_checkers, StubCommercialRegisterChecker
from app.models.package import Package


def _make_pkg() -> Package:
    return Package(
        slug="testora-sro",
        company_name="TESTORA",
        legal_suffix="s.r.o.",
        domain_name="testora.sk",
        domain_status="available",
        category="consulting",
        style_tags=["modern"],
        target_industries=["consulting"],
        included_assets=["Domain", "Logo prompt"],
        short_description="Koncept názvu pre novú spoločnosť.",
        business_case="Vhodné pre nové s.r.o.",
        slogan="Pripravené začať.",
        brand_story="Návrh identity.",
        color_palette=["#0F172A", "#2563EB", "#F8FAFC"],
        font_recommendation="Inter",
        logo_prompt="Minimalistické logo TESTORA.",
        price=1000,
        status="published",
        risk_level="low",
    )


def test_pdf_is_generated(tmp_path):
    pkg = _make_pkg()
    out = tmp_path / "out.pdf"
    path = build_pdf(pkg, out_path=str(out))
    assert os.path.exists(path)
    assert os.path.getsize(path) > 1000  # non-trivial PDF


def test_risk_stubs_return_unknown():
    orsr, tm, dom = default_checkers()
    assert orsr.check("TESTORA").level == "unknown"
    assert tm.check("TESTORA").level == "unknown"
    assert dom.check("testora.sk").level == "unknown"


def test_price_recommendation_published_in_package_response(client, admin_headers):
    r = client.post("/api/admin/packages", json={
        "company_name": "PRICECO",
        "domain_name": "priceco.sk",
        "domain_status": "owned",
        "category": "premium-skratky",
        "style_tags": ["premium"],
        "price": "100",
        "status": "published",
        "risk_level": "low",
    }, headers=admin_headers)
    assert r.status_code == 201
    pkg = r.json()
    # Recommended price should be higher than the current 100 EUR
    assert float(pkg["recommended_price"]) > 100
    assert pkg["recommended_action"] in {"raise price", "mark as premium", "publish", "generate PDF"}
