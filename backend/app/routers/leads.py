"""Public lead-submission endpoint and admin lead management.

Note: this module intentionally does NOT use `from __future__ import
annotations`. See app/routers/admin_auth.py for the full reason — in
short, slowapi's `@limiter.limit` wrapper breaks FastAPI's stringified-
annotation resolution because `functools.wraps` cannot preserve a
function's `__globals__`.
"""
import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.enums import AuditAction, PackageStatus
from app.core.ip import client_ip
from app.core.rate_limit import LEAD_PER_HOUR, LEAD_PER_MIN, limiter
from app.core.security import require_admin
from app.models.lead import Lead
from app.models.package import Package
from app.schemas.lead import LeadCreate, LeadOut, LeadStatusUpdate
from app.services import audit
from app.services.email import notify_new_lead


logger = logging.getLogger(__name__)
router = APIRouter(tags=["leads"])


@router.post("/api/public/leads", response_model=LeadOut, status_code=201)
@limiter.limit(LEAD_PER_MIN)
@limiter.limit(LEAD_PER_HOUR)
def submit_lead(request: Request, payload: LeadCreate, db: Session = Depends(get_db)):
    # Honeypot: pretend success without writing anything. Bots get a 201
    # back so they think it worked and don't retry with variations.
    if payload.website:
        logger.info("honeypot triggered (ip=%s, email=%s)", client_ip(request), payload.email)
        return LeadOut(
            id=0, package_id=payload.package_id, name=payload.name, email=payload.email,
            phone=payload.phone, company=payload.company, message=payload.message,
            offer_amount=payload.offer_amount, gdpr_consent=True, status="new",
            archived=False, created_at=datetime.utcnow(), updated_at=datetime.utcnow(),
        )

    pkg = db.get(Package, payload.package_id)
    if pkg is None:
        raise HTTPException(status_code=404, detail="Package not found")
    if pkg.status in {
        PackageStatus.sold.value,
        PackageStatus.reserved.value,
        PackageStatus.draft.value,
        PackageStatus.paused.value,
    }:
        # Kill-switch: only `published` packages accept public inquiries.
        # The public detail page already hides the form for sold/reserved
        # (see public-site/app/nazvy-firiem/[slug]/page.tsx `const blocked`);
        # this matches the API to that UI contract.
        raise HTTPException(status_code=409, detail="Inquiries are not accepted for this package")

    ip = client_ip(request)
    _enforce_db_throttles(db, ip=ip, email=payload.email, package_id=pkg.id)

    lead = Lead(
        package_id=pkg.id,
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        company=payload.company,
        message=payload.message,
        offer_amount=payload.offer_amount,
        gdpr_consent=payload.gdpr_consent,
        ip_address=ip,
        user_agent=(request.headers.get("user-agent") or "")[:320],
    )
    db.add(lead)
    db.flush()
    audit.log(db, action=AuditAction.lead_submitted, entity_type="lead", entity_id=lead.id, actor="public", meta={"package_id": pkg.id, "ip": ip})
    db.commit()
    db.refresh(lead)

    notify_new_lead(
        to_address=settings.CONTACT_EMAIL,
        lead_subject=f"Nový lead pre {pkg.company_name} {pkg.legal_suffix}",
        lead_body=f"Meno: {lead.name}\nEmail: {lead.email}\nTelefón: {lead.phone or '-'}\nSpráva:\n{lead.message or '-'}\n",
    )
    return LeadOut.model_validate(lead)


def _enforce_db_throttles(db: Session, *, ip: str, email: str, package_id: int) -> None:
    """Stricter throttles enforced at the DB level so they survive restarts.

    These complement the slowapi per-minute / per-hour limits, which are
    Redis-backed but coarse-grained. The DB checks are precise enough to stop
    one bot from spamming many different packages or rotating its IP.
    """
    now = datetime.utcnow()

    per_pair_window = now - timedelta(hours=1)
    per_pair = (
        db.query(func.count(Lead.id))
        .filter(Lead.package_id == package_id, Lead.ip_address == ip, Lead.created_at >= per_pair_window)
        .scalar() or 0
    )
    if per_pair >= settings.LEAD_PER_PACKAGE_LIMIT_PER_HOUR:
        raise HTTPException(status_code=429, detail="Too many submissions for this package")

    per_email_window = now - timedelta(days=1)
    per_email = (
        db.query(func.count(Lead.id))
        .filter(Lead.email == email, Lead.created_at >= per_email_window)
        .scalar() or 0
    )
    if per_email >= settings.LEAD_PER_EMAIL_LIMIT_PER_DAY:
        raise HTTPException(status_code=429, detail="Too many submissions for this email")


# ---- Admin lead management ----

@router.get("/api/admin/leads", response_model=list[LeadOut], dependencies=[Depends(require_admin)])
def admin_list_leads(
    db: Session = Depends(get_db),
    package_id: int | None = None,
    status: str | None = None,
):
    q = db.query(Lead)
    if package_id is not None:
        q = q.filter(Lead.package_id == package_id)
    if status is not None:
        q = q.filter(Lead.status == status)
    rows = q.order_by(Lead.created_at.desc()).limit(500).all()
    return [LeadOut.model_validate(r) for r in rows]


@router.patch("/api/admin/leads/{lead_id}", response_model=LeadOut, dependencies=[Depends(require_admin)])
def admin_update_lead(lead_id: int, payload: LeadStatusUpdate, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    lead.status = payload.status.value
    db.commit()
    db.refresh(lead)
    return LeadOut.model_validate(lead)
