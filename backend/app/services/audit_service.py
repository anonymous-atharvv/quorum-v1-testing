import logging
from typing import Any
from uuid import UUID
from datetime import datetime, UTC
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import AuditLog

logger = logging.getLogger(__name__)

class AuditService:
    async def log(
        self,
        db: AsyncSession,
        org_id: UUID,
        user_id: UUID,
        action: str,
        resource_type: str,
        resource_id: str,
        metadata: dict[str, Any] | None = None,
        ip_address: str | None = None
    ) -> AuditLog:
        """Create a new audit log entry."""
        log_entry = AuditLog(
            org_id=org_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata_=metadata or {},
            ip_address=ip_address,
            created_at=datetime.now(UTC)
        )
        db.add(log_entry)
        # We don't necessarily commit here, let the caller decide if it's part of a transaction
        return log_entry

audit_service = AuditService()
