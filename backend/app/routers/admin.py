"""Admin API: package CRUD, CSV import, scoring/AI/PDF regeneration."""
from __future__ import annotations

import csv
import io
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.enums import PackageStatus, DomainStatus, RiskLevel, AuditAction
from app.core.security import require_admin
from app.models.package import Package
from app.schemas.package import PackageCreate, PackageUpdate, PackageOut
from app.schemas.audit import AuditLogOut
from app.models.audit import AuditLog
from app.services import packages as pkg_service
from app.services import audit
from app.services.ai_generator import get_generator, BrandRequest
from app.services.pdf_generator import build_pdf, LEGAL_NOTE
from app.services.scoring import compute, ScoringInput


router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _out(db: Session, pkg: Package) -> PackageOut:
    counts = pkg_service.annotate_leads_counts(db, [pkg])
    o = PackageOut.model_validate(pkg)
    o.display_name = pkg.display_name
    o.leads_count = counts.get(pkg.id, 0)
    return o


@router.get("/packages", response_model=list[PackageOut])
def list_packages(
    db: Session = Depends(get_db),
    q: Optional[str] = None,
    status: Optional[PackageStatus] = None,
    category: Optional[str] = None,
    risk_level: Optional[RiskLevel] = None,
    domain_status: Optional[DomainStatus] = None,
    price_min: Optional[Decimal] = None,
    price_max: Optional[Decimal] = None,
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    query = db.query(Package)
    if q:
        like = f"%{q.lower()}%"
        query = query.filter(Package.company_name.ilike(like) | Package.domain_name.ilike(like))
    if status:
        query = query.filter(Package.status == status.value)
    if category:
        query = query.filter(Package.category == category)
    if risk_level:
        query = query.filter(Package.risk_level == risk_level.value)
    if domain_status:
        query = query.filter(Package.domain_status == domain_status.value)
    if price_min is not None:
        query = query.filter(Package.price >= price_min)
    if price_max is not None:
        query = query.filter(Package.price <= price_max)

    rows = query.order_by(Package.updated_at.desc()).offset(offset).limit(limit).all()
    counts = pkg_service.annotate_leads_counts(db, rows)
    out = []
    for p in rows:
        o = PackageOut.model_validate(p)
        o.display_name = p.display_name
        o.leads_count = counts.get(p.id, 0)
        out.append(o)
    return out


@router.post("/packages", response_model=PackageOut, status_code=201)
def create_package(payload: PackageCreate, db: Session = Depends(get_db), actor: str = Depends(require_admin)):
    data = payload.model_dump(exclude_unset=True)
    if not data.get("legal_disclaimer"):
        data["legal_disclaimer"] = LEGAL_NOTE
    pkg = pkg_service.create_package(db, data, actor=actor)
    return _out(db, pkg)


@router.get("/packages/{package_id}", response_model=PackageOut)
def get_package(package_id: int, db: Session = Depends(get_db)):
    pkg = db.get(Package, package_id)
    if pkg is None:
        raise HTTPException(404, "Package not found")
    return _out(db, pkg)


@router.patch("/packages/{package_id}", response_model=PackageOut)
def update_package(package_id: int, payload: PackageUpdate, db: Session = Depends(get_db), actor: str = Depends(require_admin)):
    pkg = db.get(Package, package_id)
    if pkg is None:
        raise HTTPException(404, "Package not found")
    updates = payload.model_dump(exclude_unset=True)
    # Convert enums to their values
    for k, v in list(updates.items()):
        if hasattr(v, "value"):
            updates[k] = v.value
    pkg = pkg_service.update_package(db, pkg, updates, actor=actor)
    return _out(db, pkg)


@router.delete("/packages/{package_id}", status_code=204)
def delete_package(package_id: int, db: Session = Depends(get_db), actor: str = Depends(require_admin)):
    pkg = db.get(Package, package_id)
    if pkg is None:
        raise HTTPException(404, "Package not found")
    db.delete(pkg)
    audit.log(db, action="package_deleted", entity_type="package", entity_id=package_id, actor=actor, meta={})
    db.commit()
    return Response(status_code=204)


@router.post("/packages/{package_id}/generate-content", response_model=PackageOut)
def generate_content(package_id: int, db: Session = Depends(get_db), actor: str = Depends(require_admin)):
    pkg = db.get(Package, package_id)
    if pkg is None:
        raise HTTPException(404, "Package not found")
    if pkg.status == PackageStatus.sold.value and pkg.pdf_locked:
        raise HTTPException(409, "Package is sold and locked")
    gen = get_generator()
    content = gen.generate(BrandRequest(
        company_name=pkg.company_name,
        domain_name=pkg.domain_name,
        category=pkg.category,
        style_tags=list(pkg.style_tags or []),
    ))
    pkg.short_description = content.short_description
    pkg.business_case = content.business_case
    pkg.slogan = content.slogan
    pkg.brand_story = content.brand_story
    pkg.target_industries = content.target_industries
    pkg.ideal_for = content.ideal_buyer_profile
    pkg.seo_title = content.seo_title
    pkg.meta_description = content.meta_description
    pkg.logo_prompt = content.logo_prompt
    pkg.color_palette = content.color_palette
    pkg.font_recommendation = content.font_recommendation
    if not pkg.legal_disclaimer:
        pkg.legal_disclaimer = LEGAL_NOTE
    pkg_service.refresh_scoring(pkg)
    audit.log(db, action=AuditAction.ai_content_generated, entity_type="package", entity_id=pkg.id, actor=actor, meta={})
    db.commit()
    db.refresh(pkg)
    return _out(db, pkg)


@router.post("/packages/{package_id}/generate-pdf", response_model=PackageOut)
def generate_pdf(package_id: int, db: Session = Depends(get_db), actor: str = Depends(require_admin)):
    pkg = db.get(Package, package_id)
    if pkg is None:
        raise HTTPException(404, "Package not found")
    if pkg.pdf_locked:
        raise HTTPException(409, "PDF generation is locked for this package")
    path = build_pdf(pkg)
    pkg.pdf_path = path
    audit.log(db, action=AuditAction.pdf_generated, entity_type="package", entity_id=pkg.id, actor=actor, meta={"path": path})
    db.commit()
    db.refresh(pkg)
    return _out(db, pkg)


@router.post("/packages/{package_id}/rescore", response_model=PackageOut)
def rescore(package_id: int, db: Session = Depends(get_db)):
    pkg = db.get(Package, package_id)
    if pkg is None:
        raise HTTPException(404, "Package not found")
    pkg_service.refresh_scoring(pkg)
    db.commit()
    db.refresh(pkg)
    return _out(db, pkg)


@router.get("/packages/{package_id}/score-breakdown")
def score_breakdown(package_id: int, db: Session = Depends(get_db)):
    pkg = db.get(Package, package_id)
    if pkg is None:
        raise HTTPException(404, "Package not found")
    res = compute(ScoringInput(
        company_name=pkg.company_name,
        domain_name=pkg.domain_name,
        domain_status=pkg.domain_status,
        category=pkg.category,
        risk_level=pkg.risk_level,
        style_tags=list(pkg.style_tags or []),
        current_price=Decimal(pkg.price or 0),
    ))
    return {
        "score": res.score,
        "recommended_price": str(res.recommended_price),
        "recommended_action": res.recommended_action,
        "breakdown": res.breakdown,
    }


# ---- CSV import ----

CSV_FIELDS = [
    "company_name", "legal_suffix", "domain_name", "domain_status",
    "category", "style_tags", "target_industries", "short_description",
    "price", "status", "risk_level",
]


@router.post("/packages/import-csv")
async def import_csv(file: UploadFile = File(...), db: Session = Depends(get_db), actor: str = Depends(require_admin)):
    if file.content_type not in {"text/csv", "application/vnd.ms-excel", "application/octet-stream", "text/plain"}:
        raise HTTPException(400, f"Unsupported content type: {file.content_type}")
    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or "company_name" not in reader.fieldnames or "domain_name" not in reader.fieldnames:
        raise HTTPException(400, "CSV must contain at least company_name and domain_name columns")

    created, errors = [], []
    for i, row in enumerate(reader, start=2):
        try:
            data = {
                "company_name": (row.get("company_name") or "").strip(),
                "legal_suffix": (row.get("legal_suffix") or "s.r.o.").strip(),
                "domain_name": (row.get("domain_name") or "").strip().lower(),
                "domain_status": (row.get("domain_status") or DomainStatus.unknown.value).strip(),
                "category": (row.get("category") or "").strip() or None,
                "style_tags": [t.strip() for t in (row.get("style_tags") or "").split(";") if t.strip()],
                "target_industries": [t.strip() for t in (row.get("target_industries") or "").split(";") if t.strip()],
                "short_description": (row.get("short_description") or "").strip() or None,
                "price": Decimal(row.get("price") or "0"),
                "status": (row.get("status") or PackageStatus.draft.value).strip(),
                "risk_level": (row.get("risk_level") or RiskLevel.unknown.value).strip(),
                "legal_disclaimer": LEGAL_NOTE,
            }
            if not data["company_name"] or not data["domain_name"]:
                raise ValueError("missing company_name or domain_name")
            pkg = pkg_service.create_package(db, data, actor=actor)
            created.append(pkg.id)
        except Exception as exc:
            errors.append({"row": i, "error": str(exc)})
    return {"created": created, "errors": errors}


# ---- PDF download ----

@router.get("/packages/{package_id}/pdf")
def download_pdf(package_id: int, db: Session = Depends(get_db)):
    pkg = db.get(Package, package_id)
    if pkg is None:
        raise HTTPException(404, "Package not found")
    if not pkg.pdf_path:
        raise HTTPException(404, "PDF has not been generated yet")
    return FileResponse(pkg.pdf_path, media_type="application/pdf", filename=f"{pkg.slug}.pdf")


# ---- Audit logs ----

@router.get("/audit", response_model=list[AuditLogOut])
def list_audit(
    db: Session = Depends(get_db),
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
    action: Optional[str] = None,
    limit: int = Query(200, ge=1, le=500),
):
    q = db.query(AuditLog)
    if entity_type:
        q = q.filter(AuditLog.entity_type == entity_type)
    if entity_id is not None:
        q = q.filter(AuditLog.entity_id == entity_id)
    if action:
        q = q.filter(AuditLog.action == action)
    rows = q.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [AuditLogOut.model_validate(r) for r in rows]
