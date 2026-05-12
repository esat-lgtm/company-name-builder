from enum import Enum


class PackageStatus(str, Enum):
    draft = "draft"
    published = "published"
    reserved = "reserved"
    sold = "sold"
    paused = "paused"


class DomainStatus(str, Enum):
    owned = "owned"
    available = "available"
    reserved = "reserved"
    sold = "sold"
    unknown = "unknown"


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    unknown = "unknown"


class LeadStatus(str, Enum):
    new = "new"
    contacted = "contacted"
    negotiating = "negotiating"
    won = "won"
    lost = "lost"
    spam = "spam"


class AuditAction(str, Enum):
    package_created = "package_created"
    package_updated = "package_updated"
    package_published = "package_published"
    package_reserved = "package_reserved"
    package_sold = "package_sold"
    lead_submitted = "lead_submitted"
    pdf_generated = "pdf_generated"
    ai_content_generated = "ai_content_generated"
    price_changed = "price_changed"
    status_changed = "status_changed"
