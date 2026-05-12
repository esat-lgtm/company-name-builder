from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Numeric
from sqlalchemy.orm import relationship

from app.core.db import Base
from app.core.enums import LeadStatus


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True)
    package_id = Column(Integer, ForeignKey("packages.id", ondelete="CASCADE"), nullable=False, index=True)

    name = Column(String(120), nullable=False)
    email = Column(String(160), nullable=False, index=True)
    phone = Column(String(40), nullable=True)
    company = Column(String(160), nullable=True)
    message = Column(Text, nullable=True)
    offer_amount = Column(Numeric(10, 2), nullable=True)
    gdpr_consent = Column(Boolean, nullable=False, default=False)

    status = Column(String(20), nullable=False, default=LeadStatus.new.value, index=True)
    archived = Column(Boolean, nullable=False, default=False)

    ip_address = Column(String(60), nullable=True)
    user_agent = Column(String(320), nullable=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    package = relationship("Package", back_populates="leads")
