from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.enums import LeadStatus


class LeadCreate(BaseModel):
    package_id: int
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=40)
    company: Optional[str] = Field(default=None, max_length=160)
    message: Optional[str] = Field(default=None, max_length=4000)
    offer_amount: Optional[Decimal] = Field(default=None, ge=0, le=1_000_000)
    gdpr_consent: bool
    # Honeypot. Real browsers leave this empty; naive bots fill all visible
    # fields they discover. The field is named like a legitimate one so it
    # is attractive to scrapers but is hidden via CSS on the public form.
    website: Optional[str] = Field(default=None, max_length=200)

    @field_validator("gdpr_consent")
    @classmethod
    def consent_required(cls, v: bool) -> bool:
        if not v:
            raise ValueError("GDPR consent is required")
        return v

    @field_validator("name", "company", "message", "phone")
    @classmethod
    def strip_strings(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if isinstance(v, str) else v

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.strip().lower()


class LeadStatusUpdate(BaseModel):
    status: LeadStatus


class LeadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    package_id: int
    name: str
    email: str
    phone: Optional[str]
    company: Optional[str]
    message: Optional[str]
    offer_amount: Optional[Decimal]
    gdpr_consent: bool
    status: LeadStatus
    archived: bool
    created_at: datetime
    updated_at: datetime
