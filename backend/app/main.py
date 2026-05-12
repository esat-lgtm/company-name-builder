from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.rate_limit import limiter
from app.routers import admin, admin_auth, leads, public, public_pdf


def create_app() -> FastAPI:
    app = FastAPI(
        title="Company Name Builder API",
        version="0.2.0",
        description="MVP backend for the Slovak company-name marketplace.",
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.include_router(public.router)
    app.include_router(public_pdf.router)
    app.include_router(leads.router)
    app.include_router(admin_auth.router)
    app.include_router(admin.router)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "env": settings.ENVIRONMENT}

    return app


app = create_app()
