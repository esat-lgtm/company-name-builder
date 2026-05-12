"""Idempotent seed script. Creates 20+ example name packages.

Safe to re-run — skips packages whose slug already exists.
"""
from __future__ import annotations

from decimal import Decimal
import sys

from sqlalchemy.exc import OperationalError

from app.core.db import SessionLocal
from app.core.enums import DomainStatus, PackageStatus, RiskLevel
from app.models.package import Package
from app.services import packages as pkg_service
from app.services.ai_generator import get_generator, BrandRequest
from app.services.pdf_generator import LEGAL_NOTE


SEED: list[dict] = [
    {"company_name": "BIOMA", "domain": "bioma.sk", "category": "eko-bio", "style": ["eco", "modern"], "price": "890"},
    {"company_name": "DMF", "domain": "dmf.sk", "category": "3-pismenove", "style": ["premium", "corporate"], "price": "2400", "domain_status": "owned"},
    {"company_name": "MAXORA", "domain": "maxora.sk", "category": "consulting", "style": ["premium", "modern"], "price": "1200"},
    {"company_name": "LUNERA", "domain": "lunera.sk", "category": "wellness-beauty", "style": ["wellness", "premium"], "price": "990"},
    {"company_name": "ELVORA", "domain": "elvora.sk", "category": "consulting", "style": ["modern", "premium"], "price": "1100"},
    {"company_name": "TREVIA", "domain": "trevia.sk", "category": "reality", "style": ["modern", "premium"], "price": "1300"},
    {"company_name": "NATURAQ", "domain": "naturaq.sk", "category": "eko-bio", "style": ["eco", "modern"], "price": "850"},
    {"company_name": "VITERA", "domain": "vitera.sk", "category": "wellness-beauty", "style": ["wellness", "modern"], "price": "950"},
    {"company_name": "SOLVIA", "domain": "solvia.sk", "category": "consulting", "style": ["modern", "corporate"], "price": "1050"},
    {"company_name": "KORVIA", "domain": "korvia.sk", "category": "logistika", "style": ["logistics", "corporate"], "price": "1150"},
    {"company_name": "CODENIA", "domain": "codenia.sk", "category": "it-softver", "style": ["tech", "modern"], "price": "1450"},
    {"company_name": "BUILDORA", "domain": "buildora.sk", "category": "stavebnictvo", "style": ["modern", "corporate"], "price": "990"},
    {"company_name": "SHOPIRA", "domain": "shopira.sk", "category": "ecommerce", "style": ["playful", "modern"], "price": "780"},
    {"company_name": "ACCURA", "domain": "accura.sk", "category": "uctovnictvo", "style": ["corporate", "premium"], "price": "1100"},
    {"company_name": "TASTORA", "domain": "tastora.sk", "category": "gastro", "style": ["gastro", "playful"], "price": "880"},
    {"company_name": "FRESHIO", "domain": "freshio.sk", "category": "eko-bio", "style": ["eco", "playful"], "price": "820"},
    {"company_name": "PRIMERA", "domain": "primera.sk", "category": "premium-skratky", "style": ["premium", "modern"], "price": "2200", "domain_status": "owned"},
    {"company_name": "ZENORA", "domain": "zenora.sk", "category": "wellness-beauty", "style": ["wellness", "premium"], "price": "1100"},
    {"company_name": "LOGIVA", "domain": "logiva.sk", "category": "logistika", "style": ["logistics", "modern"], "price": "990"},
    {"company_name": "TECHORA", "domain": "techora.sk", "category": "it-softver", "style": ["tech", "modern"], "price": "1350"},
    {"company_name": "REALEO", "domain": "realeo.sk", "category": "reality", "style": ["premium", "modern"], "price": "1290"},
    {"company_name": "BIOSAN", "domain": "biosan.sk", "category": "eko-bio", "style": ["eco", "wellness"], "price": "870"},
]


def _seed_one(db, row: dict) -> bool:
    base = {
        "company_name": row["company_name"],
        "legal_suffix": "s.r.o.",
        "domain_name": row["domain"],
        "domain_status": row.get("domain_status", DomainStatus.available.value),
        "category": row["category"],
        "style_tags": row["style"],
        "price": Decimal(row["price"]),
        "minimum_price": (Decimal(row["price"]) * Decimal("0.7")).quantize(Decimal("1")),
        "status": PackageStatus.published.value,
        "risk_level": RiskLevel.low.value,
        "risk_notes": ["generic safe name"],
        "legal_disclaimer": LEGAL_NOTE,
        "included_assets": [
            "Návrh názvu spoločnosti",
            "Doména (návrh)",
            "Slogan a brand koncept",
            "Návrh farieb a typografie",
            "Logo prompt",
            "Landing page",
            "PDF prezentácia",
        ],
    }
    # Fill brand content from the mock AI generator so the package detail page is rich.
    gen = get_generator()
    content = gen.generate(BrandRequest(
        company_name=base["company_name"],
        domain_name=base["domain_name"],
        category=base["category"],
        style_tags=base["style_tags"],
    ))
    base.update({
        "short_description": content.short_description,
        "business_case": content.business_case,
        "slogan": content.slogan,
        "brand_story": content.brand_story,
        "target_industries": content.target_industries,
        "ideal_for": content.ideal_buyer_profile,
        "seo_title": content.seo_title,
        "meta_description": content.meta_description,
        "logo_prompt": content.logo_prompt,
        "color_palette": content.color_palette,
        "font_recommendation": content.font_recommendation,
    })

    # Skip if a package with the same domain or slugified name already exists.
    existing = db.query(Package).filter(
        (Package.domain_name == base["domain_name"]) | (Package.company_name == base["company_name"])
    ).first()
    if existing:
        return False
    pkg_service.create_package(db, dict(base), actor="seed")
    return True


def main() -> int:
    db = SessionLocal()
    created = 0
    try:
        for row in SEED:
            try:
                if _seed_one(db, row):
                    created += 1
            except Exception as exc:
                print(f"[seed] failed for {row['company_name']}: {exc}", file=sys.stderr)
        print(f"[seed] created {created} package(s); total in DB: {db.query(Package).count()}")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OperationalError as exc:
        print(f"[seed] database not ready yet: {exc}", file=sys.stderr)
        sys.exit(0)
