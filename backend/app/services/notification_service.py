"""In-app notification creation and optional Firebase Cloud Messaging dispatch."""

from typing import Optional

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.entities import Notification

logger = get_logger("notifications")


def create_notification(
    db: Session,
    *,
    organization_id: str,
    recipient_id: str,
    event_type: str,
    title: str,
    message: str,
    project_id: Optional[str] = None,
    created_by: Optional[str] = None,
) -> Notification:
    """Create a persistent notification record and log push dispatch."""
    notif = Notification(
        organization_id=organization_id,
        recipient_id=recipient_id,
        project_id=project_id,
        event_type=event_type,
        title=title,
        message=message,
        created_by=created_by,
        status="sent",
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    logger.info(f"Notification queued [{event_type}] -> user={recipient_id}")
    return notif
