import time
import uuid as _uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import CurrentUser, get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, ValidationError
from app.core.jwt_utils import encode_jwt
from app.models.models import Organization, User, UserRole
from app.schemas.schemas import UserResponse

settings = get_settings()
router = APIRouter(prefix="/auth", tags=["auth"])
_login_attempts: dict[str, list[float]] = {}


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class Auth0CallbackRequest(BaseModel):
    token: str


class MeResponse(BaseModel):
    user: UserResponse
    org: dict


@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Dev-only login: creates user+org on first login, returns HS256 JWT."""
    if settings.is_production:
        raise ForbiddenError("Use Auth0 SSO in production")

    email = req.email.strip().lower()
    if not email or "@" not in email:
        raise ValidationError("A valid email is required")
    if not req.password:
        raise ValidationError("Password is required")

    # In-memory throttling
    now_ts = time.time()
    bucket = _login_attempts.setdefault(email, [])
    bucket[:] = [ts for ts in bucket if now_ts - ts < 60]
    if len(bucket) >= 10:
        raise ForbiddenError("Too many login attempts. Try again in a minute.")
    bucket.append(now_ts)

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user:
        org_id = _uuid.uuid4()
        org = Organization(
            id=org_id,
            name=f"{email.split('@')[1].split('.')[0].capitalize()} Corp",
            domain=email.split("@")[1],
        )
        db.add(org)
        user = User(
            id=_uuid.uuid4(),
            org_id=org_id,
            auth0_id=f"dev|{email}",
            email=email,
            display_name=email.split("@")[0].capitalize(),
            role=UserRole.ADMIN,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    payload = {
        "type": "dev_access",
        "sub": str(user.id),
        "org_id": str(user.org_id),
        "email": user.email,
        "role": user.role.value if hasattr(user.role, "value") else user.role,
        "iat": datetime.now(UTC).timestamp(),
        "exp": (datetime.now(UTC) + timedelta(days=7)).timestamp(),
    }
    token = encode_jwt(payload, settings.SECRET_KEY)

    return LoginResponse(
        access_token=token,
        user={
            "id": str(user.id),
            "email": user.email,
            "name": user.display_name,
            "role": user.role.value if hasattr(user.role, "value") else user.role,
        },
    )


@router.get("/me", response_model=MeResponse)
async def get_current_user_profile(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the authenticated user's profile and org info."""
    result = await db.execute(select(User).where(User.id == current_user.user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise ForbiddenError("User not found")

    org_result = await db.execute(
        select(Organization).where(Organization.id == current_user.org_id)
    )
    org = org_result.scalar_one_or_none()

    return MeResponse(
        user=UserResponse(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            role=user.role.value if hasattr(user.role, "value") else user.role,
            last_active_at=user.last_active_at,
            created_at=user.created_at,
        ),
        org={
            "id": str(org.id) if org else "",
            "name": org.name if org else "",
            "domain": org.domain if org else None,
            "plan": org.plan.value if org and hasattr(org.plan, "value") else "starter",
            "seat_count": org.seat_count if org else 5,
            "settings": org.settings if org else {},
            "created_at": (org.created_at.isoformat() if org else ""),
        }
        if org
        else {},
    )
