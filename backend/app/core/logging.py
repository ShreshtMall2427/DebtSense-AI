"""Structured JSON logging and immutable audit log helper."""

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON for enterprise observability."""

    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_obj)


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def record_audit_event(
    db: Session,
    *,
    organization_id: str,
    actor_id: Optional[str],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    project_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    is_security_event: bool = False,
) -> None:
    """Persist an immutable audit log entry."""
    from app.models.entities import AuditLog

    entry = AuditLog(
        organization_id=organization_id,
        created_by=actor_id,
        project_id=project_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
        ip_address=ip_address,
        is_security_event=is_security_event,
        status="recorded",
    )
    db.add(entry)
    db.commit()
