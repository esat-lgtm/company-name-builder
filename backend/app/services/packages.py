"""Domain service for company-name packages.

Encapsulates slug generation, scoring refresh and audit logging so routers
stay thin.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Optional
from slugify import slugify
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.enums import AuditAction, PackageStatus
from app.models.package import Package
from app.models.lead import Lead
from app.services import audit
from app.services.scoring import ScoringInput, compute


def _build_slug(db: Session, base: str, ignore_id: Optional[int] = None) -> str:
    # Strip dots from the input first so a Slovak legal suffix like "s.r.o."
    # collapses to "sro" instead of being split into three single-letter
    # tokens by python-slugify (which would give us "…-s-r-o"). Existing
    # rows keep whatever slug they were stored with — this only affects
    # newly-inserted packages.
    base = base.replace(".", "")
    root = slugify(base) or "balik"
    candidate = root
    n = 2
    while True:
        q = db.query(Package).filter(Package.slug == candidate)
        if ignore_id is not None:
            q = q.filter(Package.id != ignore_id)
        if not db.query(q.exists()).scalar():
            return candidate
        candidate = f"{root}-{n}"
        n += 1


def refresh_scoring(pkg: Package) -> None:
    res = compute(ScoringInput(
        company_name=pkg.company_name,
        domain_name=pkg.domain_name,
        domain_status=pkg.domain_status,
        category=pkg.category,
        risk_level=pkg.risk_level,
        style_tags=list(pkg.style_tags or []),
        current_price=Decimal(pkg.price or 0),
    ))
    pkg.score = res.score
    pkg.recommended_price = res.recommended_price
    pkg.recommended_action = res.recommended_action


def create_package(db: Session, data: dict, actor: str = "admin") -> Package:
    slug = data.pop("slug", None) or _build_slug(db, f"{data['company_name']}-{data.get('legal_suffix', 'sro')}")
    pkg = Package(slug=slug, **data)
    refresh_scoring(pkg)
    db.add(pkg)
    db.flush()
    audit.log(db, action=AuditAction.package_created, entity_type="package", entity_id=pkg.id, actor=actor, meta={"slug": pkg.slug})
    db.commit()
    db.refresh(pkg)
    return pkg


def update_package(db: Session, pkg: Package, updates: dict, actor: str = "admin") -> Package:
    price_changed = False
    status_changed = False
    old_status = pkg.status
    old_price = pkg.price

    for k, v in updates.items():
        if v is None:
            continue
        if k == "price" and Decimal(v) != Decimal(pkg.price or 0):
            price_changed = True
        if k == "status" and v != pkg.status:
            status_changed = True
        setattr(pkg, k, v)

    refresh_scoring(pkg)
    audit.log(db, action=AuditAction.package_updated, entity_type="package", entity_id=pkg.id, actor=actor, meta={"keys": list(updates.keys())})
    if price_changed:
        audit.log(db, action=AuditAction.price_changed, entity_type="package", entity_id=pkg.id, actor=actor, meta={"from": str(old_price), "to": str(pkg.price)})
    if status_changed:
        audit.log(db, action=AuditAction.status_changed, entity_type="package", entity_id=pkg.id, actor=actor, meta={"from": old_status, "to": pkg.status})
        _apply_status_side_effects(db, pkg, old_status, actor)
    db.commit()
    db.refresh(pkg)
    return pkg


def _apply_status_side_effects(db: Session, pkg: Package, old_status: str, actor: str) -> None:
    """Status kill switch: when a package becomes 'sold', archive open leads and lock PDF."""
    if pkg.status == PackageStatus.published.value:
        audit.log(db, action=AuditAction.package_published, entity_type="package", entity_id=pkg.id, actor=actor, meta={})
    if pkg.status == PackageStatus.reserved.value:
        audit.log(db, action=AuditAction.package_reserved, entity_type="package", entity_id=pkg.id, actor=actor, meta={})
    if pkg.status == PackageStatus.sold.value:
        audit.log(db, action=AuditAction.package_sold, entity_type="package", entity_id=pkg.id, actor=actor, meta={})
        pkg.pdf_locked = True
        db.query(Lead).filter(
            Lead.package_id == pkg.id,
            Lead.archived.is_(False),
        ).update({"archived": True}, synchronize_session=False)


def leads_count_for(db: Session, package_id: int) -> int:
    return db.query(func.count(Lead.id)).filter(Lead.package_id == package_id).scalar() or 0


def annotate_leads_counts(db: Session, packages: list[Package]) -> dict[int, int]:
    if not packages:
        return {}
    ids = [p.id for p in packages]
    rows = (
        db.query(Lead.package_id, func.count(Lead.id))
        .filter(Lead.package_id.in_(ids))
        .group_by(Lead.package_id)
        .all()
    )
    counts = {pid: c for pid, c in rows}
    return {pid: counts.get(pid, 0) for pid in ids}
