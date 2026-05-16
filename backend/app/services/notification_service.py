import logging
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import Notification

logger = logging.getLogger(__name__)

class NotificationService:
    async def notify(
        self,
        db: AsyncSession,
        org_id: UUID,
        user_id: UUID,
        title: str,
        message: str,
        type: str,
        resource_id: str | None = None
    ) -> Notification:
        notification = Notification(
            org_id=org_id,
            user_id=user_id,
            title=title,
            message=message,
            type=type,
            resource_id=resource_id
        )
        db.add(notification)
        # Usually we flush but don't commit, let the caller decide
        return notification

notification_service = NotificationService()
