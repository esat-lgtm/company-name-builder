from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator

from app.core.enums import PackageStatus, DomainStatus, RiskLevel


class PackageBase(BaseModel):
    company_name: str = Field(min_length=1, max_length=120)
    legal_suffix: str = Field(default="s.r.o.", max_length=20)
    domain_name: str = Field(min_length=1, max_length=160)
    domain_status: DomainStatus = DomainStatus.unknown

    category: Optional[str] = None
    target_industries: list[str] = Field(default_factory=list)
    style_tags: list[str] = Field(default_factory=list)

    short_description: Optional[str] = None
    business_case: Optional[str] = None
    slogan: Optional[str] = None
    brand_story: Optional[str] = None
    ideal_for: Optional[str] = None
    included_assets: list[str] = Field(default_factory=list)

    price: Decimal = Decimal("0")
    minimum_price: Optional[Decimal] = None

    status: PackageStatus = PackageStatus.draft
    legal_disclaimer: Optional[str] = None
    risk_level: RiskLevel = RiskLevel.unknown
    risk_notes: list[str] = Field(default_factory=list)

    color_palette: list[str] = Field(default_factory=list)
    font_recommendation: Optional[str] = None
    logo_prompt: Optional[str] = None

    seo_title: Optional[str] = None
    meta_description: Optional[str] = None

    @field_validator("domain_name")
    @classmethod
    def lower_domain(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("company_name")
    @classmethod
    def strip_company(cls, v: str) -> str:
        return v.strip()


class PackageCreate(PackageBase):
    slug: Optional[str] = None


class PackageUpdate(BaseModel):
    company_name: Optional[str] = None
    legal_suffix: Optional[str] = None
    domain_name: Optional[str] = None
    domain_status: Optional[DomainStatus] = None
    category: Optional[str] = None
    target_industries: Optional[list[str]] = None
    style_tags: Optional[list[str]] = None
    short_description: Optional[str] = None
    business_case: Optional[str] = None
    slogan: Optional[str] = None
    brand_story: Optional[str] = None
    ideal_for: Optional[str] = None
    included_assets: Optional[list[str]] = None
    price: Optional[Decimal] = None
    minimum_price: Optional[Decimal] = None
    status: Optional[PackageStatus] = None
    legal_disclaimer: Optional[str] = None
    risk_level: Optional[RiskLevel] = None
    risk_notes: Optional[list[str]] = None
    color_palette: Optional[list[str]] = None
    font_recommendation: Optional[str] = None
    logo_prompt: Optional[str] = None
    seo_title: Optional[str] = None
    meta_description: Optional[str] = None


class PackageOut(PackageBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    score: Optional[int] = None
    recommended_price: Optional[Decimal] = None
    recommended_action: Optional[str] = None
    pdf_path: Optional[str] = None
    pdf_locked: bool = False
    created_at: datetime
    updated_at: datetime
    display_name: Optional[str] = None
    leads_count: Optional[int] = None
