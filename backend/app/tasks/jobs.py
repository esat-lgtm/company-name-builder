"""Celery background jobs.

Jobs respect the kill-switch on sold packages — generating PDFs or AI content
for a sold package will short-circuit unless pdf_locked is explicitly cleared
by an admin.
"""
from __future__ import annotations

from app.core.db import SessionLocal
from app.core.enums import PackageStatus, AuditAction
from app.models.package import Package
from app.services import audit
from app.services.ai_generator import get_generator, BrandRequest
from app.services.pdf_generator import build_pdf
from app.tasks.celery_app import celery_app


def _is_killed(pkg: Package) -> bool:
    return pkg.status == PackageStatus.sold.value and pkg.pdf_locked


@celery_app.task(name="generate_pdf_for_package")
def generate_pdf_for_package(package_id: int) -> str | None:
    db = SessionLocal()
    try:
        pkg = db.get(Package, package_id)
        if pkg is None or _is_killed(pkg):
            return None
        path = build_pdf(pkg)
        pkg.pdf_path = path
        audit.log(db, action=AuditAction.pdf_generated, entity_type="package", entity_id=pkg.id, actor="worker", meta={"path": path})
        db.commit()
        return path
    finally:
        db.close()


@celery_app.task(name="generate_brand_content_for_package")
def generate_brand_content_for_package(package_id: int) -> bool:
    db = SessionLocal()
    try:
        pkg = db.get(Package, package_id)
        if pkg is None or _is_killed(pkg):
            return False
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
        audit.log(db, action=AuditAction.ai_content_generated, entity_type="package", entity_id=pkg.id, actor="worker", meta={})
        db.commit()
        return True
    finally:
        db.close()
