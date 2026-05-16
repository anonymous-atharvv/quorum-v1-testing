from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.auth import CurrentUser, get_current_user, get_db_with_rls
from app.models.models import Notification

router = APIRouter(prefix="/notifications", tags=["notifications"])

@router.get("")
async def get_notifications(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
    unread_only: bool = False
):
    query = select(Notification).where(Notification.user_id == current_user.user_id)
    if unread_only:
        query = query.where(Notification.is_read == False)
    
    query = query.order_by(Notification.created_at.desc()).limit(50)
    result = await db.execute(query)
    notifications = result.scalars().all()

    unread_count_q = await db.execute(
        select(func.count(Notification.id)).where(
            Notification.user_id == current_user.user_id,
            Notification.is_read == False
        )
    )
    unread_count = unread_count_q.scalar() or 0

    return {
        "data": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "type": n.type,
                "resource_id": n.resource_id,
                "is_read": n.is_read,
                "created_at": n.created_at
            } for n in notifications
        ],
        "unread_count": unread_count
    }

@router.post("/{id}/read")
async def mark_as_read(
    id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls)
):
    await db.execute(
        update(Notification)
        .where(Notification.id == id, Notification.user_id == current_user.user_id)
        .values(is_read=True)
    )
    await db.commit()
    return {"status": "ok"}
