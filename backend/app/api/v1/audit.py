"""Manager-only immutable audit log and security event endpoints."""

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import require_manager
from app.models.entities import AuditLog, User
from app.schemas.schemas import AuditLogOut

router = APIRouter(prefix="/audit-logs", tags=["Audit & Security"])


@router.get("", response_model=List[AuditLogOut])
def list_audit_logs(
    security_only: bool = Query(False),
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    """Manager-only: inspect immutable organization audit trail and security events."""
    query = db.query(AuditLog).filter(AuditLog.organization_id == manager.organization_id)
    if security_only:
        query = query.filter(AuditLog.is_security_event == True)  # noqa: E712
    return query.order_by(AuditLog.created_at.desc()).limit(200).all()
