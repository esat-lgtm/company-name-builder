from decimal import Decimal

from app.services.scoring import compute, ScoringInput


def test_three_letter_premium_scores_high():
    res = compute(ScoringInput(
        company_name="DMF",
        domain_name="dmf.sk",
        domain_status="owned",
        category="3-pismenove",
        risk_level="low",
        style_tags=["premium", "corporate"],
        current_price=Decimal("2400"),
    ))
    assert res.score >= 80
    assert res.recommended_action in {"mark as premium", "publish"}
    assert res.recommended_price > Decimal("500")


def test_high_risk_flags_legal_verification():
    res = compute(ScoringInput(
        company_name="MAXORA",
        domain_name="maxora.sk",
        domain_status="unknown",
        category="consulting",
        risk_level="high",
        style_tags=["premium"],
        current_price=Decimal("1200"),
    ))
    assert res.recommended_action == "verify legal risk"


def test_long_clunky_name_scores_low():
    res = compute(ScoringInput(
        company_name="AAAAAAA-Verylongnamewithlotsofletters",
        domain_name="zzzz.com",
        domain_status="unknown",
        category=None,
        risk_level="unknown",
        style_tags=[],
        current_price=Decimal("100"),
    ))
    assert res.score < 40


def test_recommended_price_responds_to_category():
    base_inputs = dict(
        domain_name="bioma.sk",
        domain_status="available",
        risk_level="low",
        style_tags=["modern"],
        current_price=Decimal("0"),
    )
    generic = compute(ScoringInput(company_name="BIOMA", category="eko-bio", **base_inputs))
    premium = compute(ScoringInput(company_name="BIOMA", category="premium-skratky", **base_inputs))
    assert premium.recommended_price >= generic.recommended_price
