from datetime import datetime

from sqlalchemy import JSON, Boolean, Column, DateTime, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship, validates

from app.core.db import Base
from app.core.enums import DomainStatus, PackageStatus, RiskLevel


# JSON on SQLite (used by tests), JSONB on Postgres so we can add GIN indexes later.
JSONFlex = JSON().with_variant(JSONB(), "postgresql")


class Package(Base):
    __tablename__ = "packages"

    id = Column(Integer, primary_key=True)

    slug = Column(String(160), unique=True, nullable=False, index=True)
    company_name = Column(String(120), nullable=False, index=True)
    legal_suffix = Column(String(20), nullable=False, default="s.r.o.")
    domain_name = Column(String(160), nullable=False, unique=True, index=True)
    domain_status = Column(String(20), nullable=False, default=DomainStatus.unknown.value)

    category = Column(String(80), nullable=True, index=True)
    target_industries = Column(JSONFlex, nullable=False, default=list)
    style_tags = Column(JSONFlex, nullable=False, default=list)

    short_description = Column(Text, nullable=True)
    business_case = Column(Text, nullable=True)
    slogan = Column(String(240), nullable=True)
    brand_story = Column(Text, nullable=True)
    ideal_for = Column(Text, nullable=True)
    included_assets = Column(JSONFlex, nullable=False, default=list)

    price = Column(Numeric(10, 2), nullable=False, default=0, index=True)
    minimum_price = Column(Numeric(10, 2), nullable=True)

    status = Column(String(20), nullable=False, default=PackageStatus.draft.value, index=True)
    legal_disclaimer = Column(Text, nullable=True)
    risk_level = Column(String(20), nullable=False, default=RiskLevel.unknown.value)
    risk_notes = Column(JSONFlex, nullable=False, default=list)

    color_palette = Column(JSONFlex, nullable=False, default=list)
    font_recommendation = Column(String(120), nullable=True)
    logo_prompt = Column(Text, nullable=True)

    seo_title = Column(String(180), nullable=True)
    meta_description = Column(String(320), nullable=True)

    score = Column(Integer, nullable=True, index=True)
    recommended_price = Column(Numeric(10, 2), nullable=True)
    recommended_action = Column(String(60), nullable=True)

    pdf_path = Column(String(240), nullable=True)
    pdf_locked = Column(Boolean, nullable=False, default=False)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    leads = relationship("Lead", back_populates="package", cascade="all, delete-orphan")

    @validates("domain_name")
    def _normalize_domain(self, _key, value):
        if value is None:
            return value
        return value.strip().lower()

    @property
    def display_name(self) -> str:
        return f"{self.company_name} {self.legal_suffix}".strip()
