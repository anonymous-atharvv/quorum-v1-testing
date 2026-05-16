"""Quorum Organizations Router — org management endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import CurrentUser, get_current_user, get_db_with_rls, require_role
from app.core.exceptions import NotFoundError
from app.models.models import Organization, User
from app.schemas.schemas import OrgResponse, OrgSettings, OrgUpdate

router = APIRouter(prefix="/org", tags=["organization"])


@router.get("", response_model=OrgResponse)
async def get_org(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Get current organization profile and settings."""
    result = await db.execute(select(Organization).where(Organization.id == current_user.org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("organization", current_user.org_id)

    count_q = await db.execute(select(func.count(User.id)).where(User.org_id == org.id))
    seats_used = count_q.scalar() or 0

    return OrgResponse(
        id=org.id,
        name=org.name,
        domain=org.domain,
        plan=org.plan.value,
        seat_count=org.seat_count,
        seats_used=seats_used,
        settings=OrgSettings(**(org.settings or {})),
        created_at=org.created_at,
    )


@router.get("/users")
async def get_org_users(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Get all users in the organization."""
    result = await db.execute(select(User).where(User.org_id == current_user.org_id))
    users = result.scalars().all()

    return {
        "data": [
            {
                "id": u.id,
                "email": u.email,
                "name": u.display_name,
                "role": u.role.value if hasattr(u.role, "value") else u.role,
                "status": "Active",
                "last_active": "Today",
            }
            for u in users
        ]
    }


@router.patch("")
async def update_org(
    data: OrgUpdate,
    current_user: CurrentUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Update organization settings. Admin only."""
    result = await db.execute(select(Organization).where(Organization.id == current_user.org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("organization", current_user.org_id)

    if data.name is not None:
        org.name = data.name
    if data.settings is not None:
        current = org.settings or {}
        current.update(data.settings)
        org.settings = current

    await db.commit()
    return {"updated": True}
