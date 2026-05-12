"""Scoring engine for company name packages.

Produces a 0–100 score, recommended price band and a recommended next action.
Inputs are pure-Python so the engine is trivially testable.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from app.core.enums import DomainStatus, RiskLevel


PREMIUM_CATEGORIES = {
    "it-softver", "premium-skratky", "3-pismenove", "real-estate", "consulting",
}


@dataclass
class ScoringInput:
    company_name: str
    domain_name: str
    domain_status: str
    category: Optional[str]
    risk_level: str
    style_tags: list[str]
    current_price: Decimal


@dataclass
class ScoringResult:
    score: int                    # 0..100
    recommended_price: Decimal
    recommended_action: str
    breakdown: dict[str, int]


def _name_core(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def _length_score(name: str) -> int:
    """Shorter names score higher, with a sweet spot at 4-6 chars."""
    n = len(_name_core(name))
    if n <= 3:
        return 18
    if n <= 5:
        return 20
    if n <= 7:
        return 16
    if n <= 9:
        return 10
    if n <= 12:
        return 6
    return 2


def _pronounceability_score(name: str) -> int:
    """Crude heuristic: count vowels and penalize long consonant runs."""
    core = _name_core(name)
    if not core:
        return 0
    vowels = set("aeiouy")
    v_count = sum(1 for c in core if c in vowels)
    ratio = v_count / len(core)
    score = 0
    if 0.30 <= ratio <= 0.55:
        score += 10
    elif 0.20 <= ratio <= 0.65:
        score += 6
    else:
        score += 2

    run = 0
    max_run = 0
    for c in core:
        if c not in vowels:
            run += 1
            max_run = max(max_run, run)
        else:
            run = 0
    if max_run <= 2:
        score += 5
    elif max_run == 3:
        score += 2
    return min(score, 15)


def _domain_match_score(name: str, domain: str) -> int:
    core = _name_core(name)
    domain_root = domain.lower().split(".")[0]
    if not core or not domain_root:
        return 0
    if core == domain_root:
        return 20  # exact match
    if core in domain_root or domain_root in core:
        return 12
    return 4


def _sk_domain_bonus(domain: str) -> int:
    return 8 if domain.lower().endswith(".sk") else 0


def _category_potential_score(category: Optional[str]) -> int:
    if not category:
        return 4
    slug = category.lower()
    if slug in PREMIUM_CATEGORIES:
        return 12
    return 7


def _brandability_score(style_tags: list[str]) -> int:
    if not style_tags:
        return 4
    tags = {t.lower() for t in style_tags}
    score = 0
    if tags & {"premium", "modern", "tech"}:
        score += 6
    if tags & {"eco", "wellness", "playful"}:
        score += 4
    if tags & {"local", "corporate"}:
        score += 3
    return min(score, 10)


def _risk_penalty(risk: str) -> int:
    mapping = {
        RiskLevel.low.value: 0,
        RiskLevel.medium.value: -6,
        RiskLevel.high.value: -18,
        RiskLevel.unknown.value: -3,
    }
    return mapping.get(risk, -3)


def _short_name_bonus(name: str) -> int:
    n = len(_name_core(name))
    if n == 3:
        return 5  # also 3-letter bonus is separately added by caller via tag
    if n <= 5:
        return 3
    return 0


def _three_letter_bonus(name: str) -> int:
    return 5 if len(_name_core(name)) == 3 else 0


def _exact_match_bonus(name: str, domain: str) -> int:
    core = _name_core(name)
    domain_root = domain.lower().split(".")[0]
    return 5 if core == domain_root else 0


def compute(inp: ScoringInput) -> ScoringResult:
    breakdown = {
        "length": _length_score(inp.company_name),
        "pronunciation": _pronounceability_score(inp.company_name),
        "domain_match": _domain_match_score(inp.company_name, inp.domain_name),
        "sk_domain": _sk_domain_bonus(inp.domain_name),
        "category": _category_potential_score(inp.category),
        "brandability": _brandability_score(inp.style_tags),
        "risk": _risk_penalty(inp.risk_level),
        "short_name": _short_name_bonus(inp.company_name),
        "three_letter": _three_letter_bonus(inp.company_name),
        "exact_domain": _exact_match_bonus(inp.company_name, inp.domain_name),
    }
    raw = sum(breakdown.values())
    score = max(0, min(100, raw))

    # Price recommendation — anchored on score, modulated by category & domain.
    base = Decimal("150")
    multiplier = Decimal(score) / Decimal("20")  # score=100 → 5x, score=20 → 1x
    recommended = (base * multiplier).quantize(Decimal("1"))
    if inp.category and inp.category.lower() in PREMIUM_CATEGORIES:
        recommended = (recommended * Decimal("1.4")).quantize(Decimal("1"))
    if inp.domain_status == DomainStatus.owned.value:
        recommended = (recommended * Decimal("1.2")).quantize(Decimal("1"))
    elif inp.domain_status == DomainStatus.unknown.value:
        recommended = (recommended * Decimal("0.85")).quantize(Decimal("1"))

    action = _recommend_action(inp, score, recommended)

    return ScoringResult(
        score=score,
        recommended_price=recommended,
        recommended_action=action,
        breakdown=breakdown,
    )


def _recommend_action(inp: ScoringInput, score: int, recommended: Decimal) -> str:
    if inp.risk_level == RiskLevel.high.value:
        return "verify legal risk"
    if inp.risk_level == RiskLevel.unknown.value:
        return "verify legal risk"
    if inp.domain_status == DomainStatus.unknown.value:
        return "verify domain"
    if score >= 80:
        if inp.category and inp.category.lower() in PREMIUM_CATEGORIES:
            return "mark as premium"
        if inp.current_price and inp.current_price < recommended * Decimal("0.8"):
            return "raise price"
        return "publish"
    if score >= 60:
        if inp.current_price and inp.current_price > recommended * Decimal("1.25"):
            return "lower price"
        return "generate PDF"
    if score >= 40:
        return "improve branding"
    return "pause"
