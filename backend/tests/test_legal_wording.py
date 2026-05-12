"""Regression tests for required legal wording across the stack.

Three mandated phrasings:

    1. "novú spoločnosť"          (or "návrh názvu pre novú spoločnosť")
    2. "predbežné posúdenie"
    3. "Obchodnom registri"

These must appear:

  - on the public package detail page (the legal_disclaimer field served
    by the API),
  - inside the generated PDF (text extracted via pypdf),
  - in the public-site copy module that powers the lead form / footer /
    marketplace banner.

We also assert that the AI mock generator refuses to emit any phrase from
the denylist.
"""
from __future__ import annotations

import os
from decimal import Decimal
from pathlib import Path

import pytest

from app.models.package import Package
from app.services.ai_generator import (
    FORBIDDEN_PHRASES,
    BrandContent,
    BrandRequest,
    MockAIBrandGenerator,
    _assert_safe_wording,
)
from app.services.pdf_generator import LEGAL_NOTE, build_pdf


REQUIRED_PHRASES = [
    "novú spoločnosť",
    "predbežné posúdenie",
    "Obchodnom registri",
]


def _missing(text: str, phrases=REQUIRED_PHRASES) -> list[str]:
    lowered = text.lower()
    return [p for p in phrases if p.lower() not in lowered]


# Phrases that, if they appear UNQUALIFIED, would constitute a guarantee or
# misrepresentation. We intentionally do NOT include "garantovaná dostupnosť"
# because the disclaimer uses it in the negated form "nie garantovaná
# dostupnosť" — that's the whole point.
GUARANTEE_CLAIMS = [
    "garantujeme zápis",
    "garantovaný zápis",
    "garantujeme dostupnosť",
    "právna garancia",
    "sme právna kancelária",
    "sme registračná služba",
    "registrujeme spoločnosti",
]


def _make_pkg(**overrides) -> Package:
    base = dict(
        slug="legalco-sro",
        company_name="LEGALCO",
        legal_suffix="s.r.o.",
        domain_name="legalco.sk",
        domain_status="available",
        category="consulting",
        style_tags=["modern"],
        target_industries=["consulting"],
        included_assets=["Doména a brand koncept"],
        short_description="Návrh názvu pre novú spoločnosť LEGALCO.",
        business_case="Predbežné posúdenie konceptu LEGALCO.",
        slogan="Pripravené začať.",
        brand_story="Návrh značky LEGALCO.",
        color_palette=["#0F172A", "#2563EB", "#F8FAFC"],
        font_recommendation="Inter",
        logo_prompt="Minimalistické logo LEGALCO.",
        price=Decimal("1000"),
        status="published",
        risk_level="low",
    )
    base.update(overrides)
    return Package(**base)


# ----- backend constants -----

def test_legal_note_contains_required_phrases():
    missing = _missing(LEGAL_NOTE)
    assert not missing, f"LEGAL_NOTE missing phrases: {missing}\nGot: {LEGAL_NOTE}"


def test_legal_note_does_not_make_guarantees():
    blob = LEGAL_NOTE.lower()
    for claim in GUARANTEE_CLAIMS:
        assert claim not in blob, f"LEGAL_NOTE must not contain {claim!r}"


# ----- PDF -----

def test_pdf_contains_required_wording(tmp_path):
    """Render a real PDF, extract its text via pypdf, and assert the
    mandated phrasings are present on the page (not just in the source).

    Skipped if DejaVu Sans is not on the host: the Helvetica fallback can't
    render Slovak diacritics (č, ž, ť) so extracted text would be unreliable.
    The Docker image ships fonts-dejavu-core so CI/prod always runs this.
    """
    pypdf = pytest.importorskip("pypdf")
    from app.services.pdf_generator import _resolve_font_family
    if _resolve_font_family() == "Helvetica":
        pytest.skip(
            "DejaVu Sans not available — install fonts-dejavu-core "
            "(Linux) or copy DejaVuSans.ttf to one of the configured paths."
        )

    pkg = _make_pkg(legal_disclaimer=None)  # → falls back to LEGAL_NOTE
    path = build_pdf(pkg, out_path=str(tmp_path / "legal.pdf"))
    assert os.path.exists(path)

    reader = pypdf.PdfReader(path)
    text = "\n".join((page.extract_text() or "") for page in reader.pages)
    missing = _missing(text)
    assert not missing, f"PDF visible text missing required phrases: {missing}"


# ----- public API -----

def test_public_detail_response_carries_disclaimer(client, admin_headers):
    """Admin creating a package without a custom disclaimer must produce
    a public response that still carries the mandated wording."""
    r = client.post("/api/admin/packages", json={
        "company_name": "PUBLEGAL",
        "domain_name": "publegal.sk",
        "domain_status": "available",
        "category": "consulting",
        "style_tags": ["modern"],
        "price": "900",
        "status": "published",
        "risk_level": "low",
    }, headers=admin_headers)
    assert r.status_code == 201, r.text
    slug = r.json()["slug"]
    pub = client.get(f"/api/public/packages/{slug}")
    assert pub.status_code == 200
    disclaimer = pub.json()["legal_disclaimer"] or ""
    missing = _missing(disclaimer)
    assert not missing, f"Public detail disclaimer missing phrases: {missing}\nGot: {disclaimer}"


# ----- public-site copy module (cross-stack text grep) -----

COPY_TS = Path(__file__).resolve().parents[2] / "public-site" / "lib" / "copy.ts"


@pytest.mark.skipif(not COPY_TS.exists(), reason="public-site/lib/copy.ts not checked out")
def test_copy_module_carries_legal_wording():
    """Static text-grep against the frontend copy module.

    The frontend has no Python tests, so this single cross-stack check
    catches regressions where a future copy edit deletes one of the
    mandated phrasings.
    """
    text = COPY_TS.read_text(encoding="utf-8")

    long_block = _slice_after(text, "LEGAL_NOTE_LONG")
    missing = _missing(long_block)
    assert not missing, f"LEGAL_NOTE_LONG missing phrases: {missing}"

    short_block = _slice_after(text, "LEGAL_NOTE_SHORT")
    for required in ["predbežné posúdenie", "Obchodnom registri"]:
        assert required.lower() in short_block.lower(), (
            f"LEGAL_NOTE_SHORT missing {required!r}"
        )

    lead_block = _slice_after(text, "legalNote:")
    for required in ["predbežné posúdenie", "novú spoločnosť"]:
        assert required.lower() in lead_block.lower(), (
            f"LEAD_FORM.legalNote missing {required!r}"
        )


def _slice_after(blob: str, anchor: str, length: int = 500) -> str:
    idx = blob.find(anchor)
    return "" if idx < 0 else blob[idx:idx + length]


# ----- AI denylist -----

def test_assert_safe_wording_passes_for_clean_output():
    gen = MockAIBrandGenerator()
    out = gen.generate(BrandRequest(
        company_name="SAFECO", domain_name="safeco.sk",
        category="consulting", style_tags=["modern"],
    ))
    _assert_safe_wording(out)  # should not raise


@pytest.mark.parametrize("forbidden", [
    "naša firma vznikla už v roku 2015",
    "garantujeme zápis vašej spoločnosti",
    "100% dostupnosť domény",
    "sme právna kancelária so skúsenosťami",
    "naša spoločnosť bola založená skupinou expertov",
])
def test_assert_safe_wording_blocks_known_violations(forbidden):
    bad = _content_with(short_description=forbidden)
    with pytest.raises(ValueError, match="forbidden phrase"):
        _assert_safe_wording(bad)


def test_forbidden_phrases_cover_three_buckets():
    blob = " ".join(FORBIDDEN_PHRASES)
    # 1) existing-company claims
    assert any(s in blob for s in ["naša firma vznikla", "naša spoločnosť vznikla", "existujeme od"])
    # 2) guarantee claims
    assert any(s in blob for s in ["garantuj", "garantovan", "právna garancia"])
    # 3) legal-service misrepresentation
    assert any(s in blob for s in ["sme právna", "sme registračná", "registrujeme spoločnosti"])


def _content_with(**fields) -> BrandContent:
    defaults = dict(
        short_description="OK", business_case="OK", slogan="OK",
        brand_story="OK", target_industries=["x"], ideal_buyer_profile="OK",
        seo_title="OK", meta_description="OK", logo_prompt="OK",
        color_palette=["#000"], font_recommendation="Inter", pdf_summary="OK",
    )
    defaults.update(fields)
    return BrandContent(**defaults)
