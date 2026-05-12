"""AI brand-content generator.

The interface is provider-agnostic. The default implementation is a MOCK
generator that produces deterministic, brand-safe Slovak content WITHOUT
claiming the company already exists.

Important wording rules (enforced by the mock generator):
- Use "Koncept názvu pre novú spoločnosť", "Návrh identity", etc.
- Never produce sentences like "Naša firma vznikla..." or "Sme tím odborníkov...".
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Protocol

from app.core.config import settings


# Phrases the AI mock generator must never emit. Three buckets:
#
#   1. "the company already exists" — implies an established business.
#   2. "the name is guaranteed / registration is guaranteed" — implies a
#      legal outcome we don't promise.
#   3. "we are a legal / registration service" — we are explicitly not.
#
# Substring match, lowercased. Keep entries short so they catch variations.
FORBIDDEN_PHRASES = [
    # 1) Existing-company claims
    "naša firma vznikla",
    "naša firma existuje",
    "naša spoločnosť bola založená",
    "naša spoločnosť vznikla",
    "naša história",
    "od svojho vzniku",
    "od roku 20",
    "už 10 rokov",
    "už 5 rokov",
    "existujeme od",
    "sme tím odborníkov",
    "naši klienti",
    "naše referencie",
    # 2) Guarantee claims
    "garantujeme",
    "garantovaná dostupnosť",
    "garantovaný zápis",
    "zápis je garantovaný",
    "právna garancia",
    "právne garantovan",
    "100% dostupn",
    # 3) Service-misrepresentation claims
    "sme právna",
    "sme advokátska",
    "sme registračná služba",
    "registrujeme spoločnosti",
    "zápisujeme spoločnosti",
]


@dataclass
class BrandContent:
    short_description: str
    business_case: str
    slogan: str
    brand_story: str
    target_industries: list[str]
    ideal_buyer_profile: str
    seo_title: str
    meta_description: str
    logo_prompt: str
    color_palette: list[str]
    font_recommendation: str
    pdf_summary: str

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class BrandRequest:
    company_name: str
    domain_name: str
    category: str | None = None
    style_tags: list[str] | None = None


class AIBrandGenerator(Protocol):
    def generate(self, req: BrandRequest) -> BrandContent: ...


_STYLE_TO_PALETTE = {
    "modern": ["#0F172A", "#2563EB", "#F8FAFC", "#94A3B8"],
    "premium": ["#0B0B0B", "#C9A24A", "#F5F2EC", "#1F1F1F"],
    "eco": ["#1B4332", "#74C69D", "#F7FFF7", "#2D6A4F"],
    "tech": ["#0A0F1E", "#00D1FF", "#0F172A", "#E2E8F0"],
    "local": ["#1E40AF", "#FACC15", "#FFFFFF", "#0F172A"],
    "corporate": ["#1F2937", "#3B82F6", "#F9FAFB", "#6B7280"],
    "playful": ["#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF"],
    "wellness": ["#E9C46A", "#2A9D8F", "#F4F1DE", "#264653"],
    "logistics": ["#0F3057", "#E5383B", "#FFFFFF", "#3A506B"],
    "gastro": ["#7F1D1D", "#F59E0B", "#FFF7ED", "#1F2937"],
}

_STYLE_TO_FONT = {
    "modern": "Inter / Manrope",
    "premium": "Playfair Display + Inter",
    "tech": "Space Grotesk / JetBrains Mono",
    "eco": "DM Sans / Fraunces",
    "corporate": "IBM Plex Sans",
    "playful": "Poppins / Quicksand",
    "wellness": "Cormorant Garamond + Inter",
    "gastro": "Lora + Inter",
    "logistics": "Barlow / Inter",
}

_CATEGORY_LABEL = {
    "it-softver": "IT a softvér",
    "stavebnictvo": "Stavebníctvo",
    "ecommerce": "E-commerce",
    "reality": "Reality",
    "consulting": "Consulting",
    "uctovnictvo": "Účtovníctvo",
    "wellness-beauty": "Wellness a beauty",
    "gastro": "Gastro",
    "logistika": "Logistika",
    "eko-bio": "Eko a bio",
    "premium-skratky": "Premium krátke názvy",
    "3-pismenove": "3-písmenkové názvy",
}


def _palette_for(style_tags: list[str] | None) -> list[str]:
    if not style_tags:
        return _STYLE_TO_PALETTE["modern"]
    for tag in style_tags:
        if tag.lower() in _STYLE_TO_PALETTE:
            return _STYLE_TO_PALETTE[tag.lower()]
    return _STYLE_TO_PALETTE["modern"]


def _font_for(style_tags: list[str] | None) -> str:
    if not style_tags:
        return "Inter"
    for tag in style_tags:
        if tag.lower() in _STYLE_TO_FONT:
            return _STYLE_TO_FONT[tag.lower()]
    return "Inter"


def _category_label(category: str | None) -> str:
    if not category:
        return "univerzálne odvetvia"
    return _CATEGORY_LABEL.get(category.lower(), category)


class MockAIBrandGenerator:
    """Deterministic mock — safe to ship in MVP, no external calls."""

    def generate(self, req: BrandRequest) -> BrandContent:
        name = req.company_name.strip()
        domain = req.domain_name.strip().lower()
        category_label = _category_label(req.category)
        style = req.style_tags or []

        short_description = (
            f"Návrh názvu {name} pre novú spoločnosť s doménou {domain} a pripraveným "
            f"brand konceptom. Vhodné pre: {category_label}."
        )
        business_case = (
            f"Balík {name} je určený pre zakladateľov novej s.r.o., ktorí chcú začať "
            f"s krátkym, zapamätateľným názvom, doménou {domain} a prvotnou vizuálnou "
            f"identitou. Obsah predstavuje podnikateľský koncept a predbežné posúdenie, "
            f"nie potvrdenie zápisu do obchodného registra."
        )
        slogan = f"{name}. Pripravené začať."
        brand_story = (
            f"{name} je návrh názvu pre budúcu značku v segmente {category_label}. "
            f"Identitu tvorí čisté logo, prepracovaná farebná paleta a doména {domain}, "
            f"ktoré spolu vytvárajú rýchly štart novej spoločnosti."
        )
        target_industries = _industries_for_category(req.category)
        ideal_buyer = (
            "Zakladateľ novej s.r.o., ktorý hľadá pripravený názov, doménu a brand "
            "koncept bez nutnosti hľadať každú časť identity samostatne."
        )
        seo_title = (
            f"{name} s.r.o. — návrh názvu pre novú spoločnosť, doména {domain}"
        )
        meta_description = (
            f"Pripravený návrh názvu {name} pre novú spoločnosť s doménou {domain}, "
            f"sloganom a vizuálnou identitou. Vhodné pre {category_label}. "
            f"Predbežné posúdenie; finálne overenie v Obchodnom registri SR."
        )[:300]
        logo_prompt = (
            f"Minimalistické logo pre značku „{name}“. Štýl: "
            f"{', '.join(style) if style else 'modern, clean'}. "
            f"Sans-serif typografia, žiadne pozadie, vektorový tvar, vyvážená kompozícia."
        )
        palette = _palette_for(style)
        font = _font_for(style)
        pdf_summary = (
            f"Balík {name} obsahuje návrh názvu pre novú spoločnosť, doménu {domain}, "
            f"slogan, farebnú paletu, typografiu, návrh loga a landing page. "
            f"Predbežné posúdenie dostupnosti; finálne overenie v Obchodnom registri SR pred zápisom novej s.r.o."
        )

        result = BrandContent(
            short_description=short_description,
            business_case=business_case,
            slogan=slogan,
            brand_story=brand_story,
            target_industries=target_industries,
            ideal_buyer_profile=ideal_buyer,
            seo_title=seo_title,
            meta_description=meta_description,
            logo_prompt=logo_prompt,
            color_palette=palette,
            font_recommendation=font,
            pdf_summary=pdf_summary,
        )
        _assert_safe_wording(result)
        return result


def _industries_for_category(category: str | None) -> list[str]:
    mapping = {
        "it-softver": ["softvérové štúdiá", "SaaS startupy", "IT consulting"],
        "stavebnictvo": ["stavebné firmy", "remeselné služby", "developeri"],
        "ecommerce": ["online obchody", "D2C značky", "dropshipping"],
        "reality": ["realitné kancelárie", "developerské projekty", "správa nehnuteľností"],
        "consulting": ["business consulting", "stratégia", "manažérske poradenstvo"],
        "uctovnictvo": ["účtovné kancelárie", "daňové poradenstvo", "audit"],
        "wellness-beauty": ["kozmetické salóny", "spa štúdiá", "fitness"],
        "gastro": ["reštaurácie", "kaviarne", "catering"],
        "logistika": ["preprava", "skladovanie", "kuriérske služby"],
        "eko-bio": ["bio potraviny", "udržateľné značky", "eko služby"],
        "premium-skratky": ["holdingy", "investičné spoločnosti", "prémiové značky"],
        "3-pismenove": ["agentúry", "holdingy", "prémiové značky"],
    }
    if not category:
        return ["univerzálne použitie"]
    return mapping.get(category.lower(), ["univerzálne použitie"])


def _assert_safe_wording(content: BrandContent) -> None:
    blob = " ".join([
        content.short_description, content.business_case, content.slogan,
        content.brand_story, content.ideal_buyer_profile, content.seo_title,
        content.meta_description, content.pdf_summary,
    ]).lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in blob:
            raise ValueError(f"AI output contains forbidden phrase: {phrase!r}")


def get_generator() -> AIBrandGenerator:
    """Back-compat shim. Prefer `app.services.providers.get_ai_generator()`.

    This indirection exists so existing call sites keep working while the
    actual provider selection lives in `app.services.providers`.
    """
    from app.services.providers import get_ai_generator
    return get_ai_generator()
