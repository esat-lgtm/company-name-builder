"""Public download of the PDF presentation."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.enums import PackageStatus
from app.models.package import Package
from app.services.pdf_generator import build_pdf

router = APIRouter(tags=["public"])


@router.get("/api/public/packages/{slug}/pdf")
def public_download_pdf(slug: str, db: Session = Depends(get_db)):
    pkg = db.query(Package).filter(Package.slug == slug).first()
    if pkg is None or pkg.status in {PackageStatus.draft.value, PackageStatus.paused.value}:
        raise HTTPException(404, "Package not found")
    if pkg.pdf_locked:
        # Sold + locked: do not regenerate, but allow serving existing file if present.
        if not pkg.pdf_path:
            raise HTTPException(404, "PDF is not available")
    if not pkg.pdf_path:
        path = build_pdf(pkg)
        pkg.pdf_path = path
        db.commit()
    return FileResponse(pkg.pdf_path, media_type="application/pdf", filename=f"{pkg.slug}.pdf")
