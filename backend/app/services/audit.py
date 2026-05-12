from typing import Optional
from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.core.enums import AuditAction


def log(
    db: Session,
    *,
    action: AuditAction | str,
    entity_type: str,
    entity_id: Optional[int] = None,
    actor: Optional[str] = None,
    meta: Optional[dict] = None,
) -> AuditLog:
    entry = AuditLog(
        action=action.value if isinstance(action, AuditAction) else action,
        entity_type=entity_type,
        entity_id=entity_id,
        actor=actor,
        meta=meta or {},
    )
    db.add(entry)
    db.flush()
    return entry
