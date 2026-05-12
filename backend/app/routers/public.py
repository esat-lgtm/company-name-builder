"""Public, unauthenticated API used by the marketplace and detail pages."""
from __future__ import annotations

from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, and_
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.enums import PackageStatus, DomainStatus
from app.models.package import Package
from app.schemas.package import PackageOut

router = APIRouter(prefix="/api/public", tags=["public"])


PUBLIC_STATUSES = {PackageStatus.published.value, PackageStatus.reserved.value, PackageStatus.sold.value}


def _serialize(pkg: Package) -> PackageOut:
    data = PackageOut.model_validate(pkg)
    data.display_name = pkg.display_name
    return data


@router.get("/packages", response_model=list[PackageOut])
def list_packages(
    db: Session = Depends(get_db),
    q: Optional[str] = Query(None, description="search by company name"),
    category: Optional[str] = None,
    industry: Optional[str] = None,
    style: Optional[str] = None,
    domain_available: Optional[bool] = None,
    price_min: Optional[Decimal] = None,
    price_max: Optional[Decimal] = None,
    limit: int = Query(60, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    query = db.query(Package).filter(Package.status.in_(PUBLIC_STATUSES))
    if q:
        like = f"%{q.lower()}%"
        query = query.filter(or_(
            Package.company_name.ilike(like),
            Package.domain_name.ilike(like),
        ))
    if category:
        query = query.filter(Package.category == category)
    if domain_available is True:
        query = query.filter(Package.domain_status.in_([DomainStatus.owned.value, DomainStatus.available.value]))
    if price_min is not None:
        query = query.filter(Package.price >= price_min)
    if price_max is not None:
        query = query.filter(Package.price <= price_max)

    # Sort: published first, then by score desc, then by price
    rows = query.order_by(Package.score.desc().nullslast(), Package.price.asc()).offset(offset).limit(limit).all()

    # Python-side filtering for JSON fields (style/industry) — small dataset.
    if style:
        rows = [p for p in rows if style.lower() in {s.lower() for s in (p.style_tags or [])}]
    if industry:
        rows = [p for p in rows if industry.lower() in {s.lower() for s in (p.target_industries or [])}]

    return [_serialize(p) for p in rows]


@router.get("/packages/{slug}", response_model=PackageOut)
def get_package(slug: str, db: Session = Depends(get_db)):
    pkg = db.query(Package).filter(Package.slug == slug).first()
    if pkg is None or pkg.status == PackageStatus.draft.value or pkg.status == PackageStatus.paused.value:
        raise HTTPException(status_code=404, detail="Package not found")
    return _serialize(pkg)


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    rows = (
        db.query(Package.category)
        .filter(Package.status.in_(PUBLIC_STATUSES), Package.category.isnot(None))
        .distinct()
        .all()
    )
    return [r[0] for r in rows if r[0]]
