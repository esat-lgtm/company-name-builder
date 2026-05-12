from __future__ import annotations

import logging
import secrets
import sys

from pydantic_settings import BaseSettings, SettingsConfigDict


logger = logging.getLogger(__name__)


# Substring/equality denylist for production secret validation.
#
# All values stored lowercase. The check (`value.strip().lower() in _INSECURE_VALUES`)
# is equality-only, so include every spelling variant a placeholder might take.
# In particular, the .env.production.example uses `CHANGE_ME` (underscore) —
# we must list `change_me` here too, otherwise an operator who forgets to
# replace placeholders ships them silently to prod.
_INSECURE_VALUES = {
    "change-me",
    "change-me-in-production-please",
    "change_me",
    "changeme",
    "your-secret-key-here",
    "your-key-here",
    "placeholder",
    "todo",
    "tbd",
    "dev-admin-token",
    "secret",
    "password",
    "admin",
    "",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "change-me"

    DATABASE_URL: str = "postgresql+psycopg2://cnb:cnb@postgres:5432/cnb"

    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/1"

    # Admin auth — see app/core/auth.py.
    # Username + bcrypt-hashed password (generated via
    # `python -m app.scripts.hash_password`).
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD_HASH: str = ""  # set in production
    # Optional static API token for CI / automation. Empty disables it.
    ADMIN_API_TOKEN: str = ""

    JWT_ALG: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 8  # 8 hours

    # Rate limiting
    LEAD_RATE_LIMIT_PER_MIN: int = 5
    LEAD_RATE_LIMIT_PER_HOUR: int = 30
    LEAD_PER_PACKAGE_LIMIT_PER_HOUR: int = 3   # extra throttle per (ip, package)
    LEAD_PER_EMAIL_LIMIT_PER_DAY: int = 5      # one person, all packages
    ADMIN_LOGIN_RATE_LIMIT: str = "10/minute"

    PUBLIC_BASE_URL: str = "http://localhost:3000"
    CONTACT_EMAIL: str = "info@example.sk"
    CONTACT_PHONE: str = "+421 900 000 000"

    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:3001"

    AI_PROVIDER: str = "mock"
    AI_API_KEY: str = ""

    DOMAIN_PROVIDER: str = "stub"        # stub | cloudflare
    CLOUDFLARE_API_TOKEN: str = ""
    CLOUDFLARE_ACCOUNT_ID: str = ""

    ORSR_PROVIDER: str = "stub"          # stub | <future>
    TRADEMARK_PROVIDER: str = "stub"     # stub | <future>

    SMTP_HOST: str = ""
    SMTP_PORT: str = ""
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""

    PDF_STORAGE_DIR: str = "storage/pdfs"
    PDF_FONT_PATHS: str = (
        # Will be searched in order. First file that exists wins.
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf,"
        "/usr/share/fonts/dejavu/DejaVuSans.ttf,"
        "/Library/Fonts/DejaVuSans.ttf,"
        "C:/Windows/Fonts/DejaVuSans.ttf"
    )

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() in {"production", "prod"}

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def smtp_configured(self) -> bool:
        return bool(self.SMTP_HOST and self.SMTP_PORT and self.SMTP_FROM)

    def validate_for_runtime(self) -> None:
        """Refuse to keep going if production is misconfigured.

        Called once on application startup. Raises in production when any
        well-known insecure default is still in place. In development we only
        log warnings so the dev experience stays fast.
        """
        problems: list[str] = []
        if self.SECRET_KEY.strip().lower() in _INSECURE_VALUES:
            problems.append("SECRET_KEY is set to a default/insecure value")
        if not self.ADMIN_PASSWORD_HASH and not self.ADMIN_API_TOKEN:
            problems.append("Neither ADMIN_PASSWORD_HASH nor ADMIN_API_TOKEN is set")
        if self.ADMIN_API_TOKEN and self.ADMIN_API_TOKEN.strip().lower() in _INSECURE_VALUES:
            problems.append("ADMIN_API_TOKEN is set to a default/insecure value")
        if self.ADMIN_API_TOKEN and len(self.ADMIN_API_TOKEN) < 24:
            problems.append("ADMIN_API_TOKEN must be at least 24 characters")

        if not problems:
            return
        if self.is_production:
            for p in problems:
                logger.error("config: %s", p)
            sys.exit(
                "Refusing to start in production: " + "; ".join(problems)
                + ". See README → Environment variables."
            )
        for p in problems:
            logger.warning("config (dev): %s", p)


settings = Settings()
settings.validate_for_runtime()
