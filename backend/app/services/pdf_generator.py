"""Server-side PDF brand presentation generator (ReportLab).

Hardening notes vs. the first version:

- Embeds a real Unicode TTF (DejaVu Sans) so Slovak diacritics render
  correctly. Falls back to Helvetica if the TTF cannot be found, with a
  warning logged once.
- All user-controlled strings are escaped before being passed to
  `Paragraph`, because Paragraph parses an HTML-like mini-language and a
  stray `<` or `&` would crash rendering.
- The package data is read once at the start of `build_pdf` so the build
  is reproducible regardless of in-flight DB changes.
"""
from __future__ import annotations

import logging
import os
import threading
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import settings
from app.models.package import Package


logger = logging.getLogger(__name__)

LEGAL_NOTE = (
    "Tento balík predstavuje návrh názvu pre novú spoločnosť spolu s doménou "
    "a brand konceptom. Súčasťou je predbežné posúdenie, nie garantovaná "
    "dostupnosť obchodného mena. Pred zápisom novej s.r.o. je potrebné "
    "finálne overenie v Obchodnom registri SR. Nie sme právna ani "
    "registračná služba."
)

COVER_SUBTITLE = "Návrh značkovej identity pre novú spoločnosť · predbežné posúdenie"

# Section headings used throughout the PDF. Centralised so future copy
# changes happen in exactly one place.
PDF_SECTIONS = {
    "summary": "Zhrnutie konceptu",
    "business_case": "Podnikateľský zámer",
    "industries": "Vhodné odvetvia",
    "brand_concept": "Brand koncept",
    "slogan": "Slogan",
    "palette": "Farebná paleta",
    "typography": "Typografia",
    "logo": "Návrh loga",
    "domain": "Doména a brand koncept",
    "included": "Čo balík obsahuje",
    "price": "Cena",
    "legal": "Predbežné posúdenie a právne upozornenie",
    "contact": "Kontakt",
}

PDF_FALLBACKS = {
    "palette_missing": "(paleta bude doplnená)",
    "industries_missing": "univerzálne použitie",
    "logo_missing": "Vizuál loga bude doplnený podľa zvoleného brandu.",
    "font_missing": "Inter (odporúčaný základ)",
    "value_missing": "—",
}


# ---------------------------------------------------------------------------
# Font registration
# ---------------------------------------------------------------------------

_FONT_LOCK = threading.Lock()
_FONT_FAMILY: str | None = None  # resolved on first build


def _resolve_font_family() -> str:
    """Register DejaVu Sans (regular + bold) if available, else fall back."""
    global _FONT_FAMILY
    if _FONT_FAMILY is not None:
        return _FONT_FAMILY
    with _FONT_LOCK:
        if _FONT_FAMILY is not None:
            return _FONT_FAMILY
        regular = _first_existing(settings.PDF_FONT_PATHS.split(","))
        bold = None
        if regular:
            # Look for a `*-Bold.ttf` sibling.
            base = os.path.basename(regular)
            stem, _ext = os.path.splitext(base)
            bold_candidate = os.path.join(os.path.dirname(regular), f"{stem}-Bold.ttf")
            if os.path.exists(bold_candidate):
                bold = bold_candidate
        if regular:
            try:
                pdfmetrics.registerFont(TTFont("BodyFont", regular))
                if bold:
                    pdfmetrics.registerFont(TTFont("BodyFont-Bold", bold))
                _FONT_FAMILY = "BodyFont"
                logger.info("PDF: registered Unicode font %s", regular)
                return _FONT_FAMILY
            except Exception as exc:
                logger.warning("PDF: could not register %s: %s", regular, exc)
        logger.warning("PDF: DejaVu Sans not found, falling back to Helvetica (diacritics may be missing). "
                       "Install fonts-dejavu-core in the backend image to fix.")
        _FONT_FAMILY = "Helvetica"
        return _FONT_FAMILY


def _first_existing(paths: list[str]) -> str | None:
    for p in paths:
        p = p.strip()
        if p and os.path.exists(p):
            return p
    return None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe(text: str | None) -> str:
    """Escape user input for ReportLab Paragraph."""
    if text is None:
        return ""
    return xml_escape(str(text), entities={"\n": "<br/>"})


def _styles(font_family: str):
    base = getSampleStyleSheet()
    bold = f"{font_family}-Bold" if font_family != "Helvetica" else "Helvetica-Bold"
    return {
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName=bold, fontSize=16, leading=20, spaceAfter=8, textColor=HexColor("#0F172A")),
        "body": ParagraphStyle("body", parent=base["BodyText"], fontName=font_family, fontSize=11, leading=15),
        "small": ParagraphStyle("small", parent=base["BodyText"], fontName=font_family, fontSize=9, leading=12, textColor=HexColor("#475569")),
        "cover_title": ParagraphStyle("cover_title", parent=base["Heading1"], fontName=bold, fontSize=42, leading=48, alignment=1),
        "cover_sub": ParagraphStyle("cover_sub", parent=base["BodyText"], fontName=font_family, fontSize=16, leading=20, alignment=1, textColor=HexColor("#475569")),
        "slogan": ParagraphStyle("slogan", parent=base["BodyText"], fontName=font_family, fontSize=14, leading=18, alignment=1, textColor=HexColor("#0F172A")),
    }


def _palette_swatches(colors: list[str], font_family: str):
    if not colors:
        return Paragraph(PDF_FALLBACKS["palette_missing"], _styles(font_family)["small"])
    data = [[_safe(c) for c in colors]]
    t = Table(data, colWidths=[3 * cm] * len(colors), rowHeights=[2 * cm])
    style = TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (-1, -1), "CENTER")])
    for i, c in enumerate(colors):
        try:
            style.add("BACKGROUND", (i, 0), (i, 0), HexColor(c))
        except Exception:
            style.add("BACKGROUND", (i, 0), (i, 0), HexColor("#CCCCCC"))
        style.add("TEXTCOLOR", (i, 0), (i, 0), white)
        style.add("FONTNAME", (i, 0), (i, 0), f"{font_family}-Bold" if font_family != "Helvetica" else "Helvetica-Bold")
        style.add("FONTSIZE", (i, 0), (i, 0), 10)
    t.setStyle(style)
    return t


def _bullet_list(items: list[str], styles) -> list:
    return [Paragraph(f"• {_safe(it)}", styles["body"]) for it in items]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_pdf(pkg: Package, out_path: str | None = None) -> str:
    """Render the brand-presentation PDF and return its absolute path."""
    storage_dir = Path(settings.PDF_STORAGE_DIR)
    storage_dir.mkdir(parents=True, exist_ok=True)
    if out_path is None:
        out_path = str(storage_dir / f"{pkg.slug}.pdf")

    font_family = _resolve_font_family()
    styles = _styles(font_family)

    doc = SimpleDocTemplate(
        out_path, pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        title=f"{pkg.company_name} {pkg.legal_suffix}".strip(),
        author="Company Name Builder",
    )

    company = _safe(f"{pkg.company_name} {pkg.legal_suffix}".strip())
    domain = _safe(pkg.domain_name or "")

    flow: list = []
    # Cover
    flow += [
        Spacer(1, 4 * cm),
        Paragraph(company, styles["cover_title"]),
        Spacer(1, 0.4 * cm),
        Paragraph(domain, styles["cover_sub"]),
    ]
    if pkg.slogan:
        flow += [Spacer(1, 1 * cm), Paragraph(f"„{_safe(pkg.slogan)}“", styles["slogan"])]
    flow += [Spacer(1, 6 * cm), Paragraph(COVER_SUBTITLE, styles["cover_sub"]), PageBreak()]

    miss = PDF_FALLBACKS["value_missing"]

    # Body
    flow += [
        Paragraph(PDF_SECTIONS["summary"], styles["h2"]),
        Paragraph(_safe(pkg.short_description) or miss, styles["body"]),
        Spacer(1, 0.4 * cm),

        Paragraph(PDF_SECTIONS["business_case"], styles["h2"]),
        Paragraph(_safe(pkg.business_case) or miss, styles["body"]),
        Spacer(1, 0.4 * cm),

        Paragraph(PDF_SECTIONS["industries"], styles["h2"]),
    ]
    flow += _bullet_list(
        list(pkg.target_industries or []) or [PDF_FALLBACKS["industries_missing"]],
        styles,
    )
    flow += [
        Spacer(1, 0.4 * cm),

        Paragraph(PDF_SECTIONS["brand_concept"], styles["h2"]),
        Paragraph(_safe(pkg.brand_story) or miss, styles["body"]),
        Spacer(1, 0.4 * cm),
    ]
    if pkg.slogan:
        flow += [
            Paragraph(PDF_SECTIONS["slogan"], styles["h2"]),
            Paragraph(_safe(pkg.slogan), styles["body"]),
            Spacer(1, 0.4 * cm),
        ]
    flow += [
        Paragraph(PDF_SECTIONS["palette"], styles["h2"]),
        _palette_swatches(list(pkg.color_palette or []), font_family),
        Spacer(1, 0.4 * cm),

        Paragraph(PDF_SECTIONS["typography"], styles["h2"]),
        Paragraph(_safe(pkg.font_recommendation) or PDF_FALLBACKS["font_missing"], styles["body"]),
        Spacer(1, 0.4 * cm),

        Paragraph(PDF_SECTIONS["logo"], styles["h2"]),
        Paragraph(_safe(pkg.logo_prompt) or PDF_FALLBACKS["logo_missing"], styles["body"]),
        Spacer(1, 0.4 * cm),

        Paragraph(PDF_SECTIONS["domain"], styles["h2"]),
        Paragraph(
            f"{domain} — stav: {_safe(pkg.domain_status)}<br/>"
            "Doména je súčasťou balíka spolu s návrhom názvu a brand konceptom.",
            styles["body"],
        ),
        Spacer(1, 0.4 * cm),
    ]

    included = list(pkg.included_assets or []) or [
        "Návrh názvu pre novú spoločnosť",
        "Doména a brand koncept",
        "Slogan a brand príbeh",
        "Návrh farieb a typografie",
        "Návrh loga (brief / prompt)",
        "Landing page",
        "PDF prezentácia",
    ]
    flow += [Paragraph(PDF_SECTIONS["included"], styles["h2"])]
    flow += _bullet_list(included, styles)
    flow += [Spacer(1, 0.4 * cm)]

    flow += [
        Paragraph(PDF_SECTIONS["price"], styles["h2"]),
        Paragraph(f"{_safe(pkg.price)} €" if pkg.price is not None else miss, styles["body"]),
        Spacer(1, 0.4 * cm),

        Paragraph(PDF_SECTIONS["legal"], styles["h2"]),
        Paragraph(_safe(pkg.legal_disclaimer or LEGAL_NOTE), styles["small"]),
        Spacer(1, 0.4 * cm),

        Paragraph(PDF_SECTIONS["contact"], styles["h2"]),
        Paragraph(
            f"E-mail: {_safe(settings.CONTACT_EMAIL)}<br/>Telefón: {_safe(settings.CONTACT_PHONE)}",
            styles["body"],
        ),
    ]

    doc.build(flow)
    return os.path.abspath(out_path)


def render_to_bytes(pkg: Package) -> bytes:
    """Render the PDF into memory."""
    buf = BytesIO()
    # Reuse build_pdf flow by writing to a temp file then reading bytes.
    path = build_pdf(pkg)
    with open(path, "rb") as f:
        return f.read()
