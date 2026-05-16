import logging
import uuid
from collections.abc import Mapping

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db, set_rls_org_id
from app.core.exceptions import ForbiddenError
from app.core.token_verifier import verify_access_token
from app.models.models import Organization, User, UserRole

logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)


class CurrentUser:
    def __init__(self, user_id: uuid.UUID, org_id: uuid.UUID, email: str, role: str):
        self.user_id = user_id
        self.org_id = org_id
        self.email = email
        self.role = role

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_facilitator(self) -> bool:
        return self.role in ("admin", "facilitator")


def _payload_to_current_user(payload: Mapping[str, object]) -> CurrentUser:
    try:
        user_id = uuid.UUID(str(payload["sub"]))
        org_id = uuid.UUID(str(payload["org_id"]))
        email = str(payload["email"])
        role = str(payload.get("role", "member"))
    except (KeyError, ValueError, TypeError) as exc:
        raise ForbiddenError("Invalid authentication claims") from exc
    return CurrentUser(user_id=user_id, org_id=org_id, email=email, role=role)


async def _lookup_or_create_user(
    db: AsyncSession, auth0_id: str, email: str, name: str | None = None
) -> User:
    result = await db.execute(select(User).where(User.auth0_id == auth0_id))
    user = result.scalar_one_or_none()
    if user:
        return user

    org_id = uuid.uuid4()
    domain = email.split("@")[1] if "@" in email else "unknown.com"
    org = Organization(
        id=org_id,
        name=_org_name_from_domain(domain),
        domain=domain,
    )
    db.add(org)

    user = User(
        id=uuid.uuid4(),
        org_id=org_id,
        auth0_id=auth0_id,
        email=email,
        display_name=name or email.split("@")[0].capitalize(),
        role=UserRole.ADMIN,
    )
    db.add(user)
    await db.flush()
    logger.info("Provisioned new org=%s user=%s from Auth0 login", org_id, auth0_id)
    return user


def _org_name_from_domain(domain: str) -> str:
    return domain.split(".")[0].capitalize() + " Corp"


async def _resolve_user_from_payload(
    payload: Mapping[str, object], db: AsyncSession
) -> CurrentUser:
    if payload.get("type") == "dev_access":
        return _payload_to_current_user(payload)
    auth0_id = str(payload.get("sub", ""))
    if not auth0_id:
        raise ForbiddenError("Invalid authentication token: missing subject")
    email = str(payload.get("email", "")) or f"{auth0_id}@auth0.user"
    name = str(payload.get("name", "")) or None
    user = await _lookup_or_create_user(db, auth0_id, email, name)
    return CurrentUser(
        user_id=user.id,
        org_id=user.org_id,
        email=user.email,
        role=user.role.value,
    )


async def get_current_user_from_token(token: str, db: AsyncSession | None = None) -> CurrentUser:
    payload = await verify_access_token(token)
    if payload.get("type") == "dev_access":
        return _payload_to_current_user(payload)
    if db is None:
        raise ForbiddenError("Database session required for Auth0 token verification")
    return await _resolve_user_from_payload(payload, db)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    if not credentials:
        raise ForbiddenError("Missing authentication token")
    from app.core.token_verifier import TokenValidationError

    try:
        payload = await verify_access_token(credentials.credentials)
    except TokenValidationError as e:
        raise ForbiddenError(str(e))
    return await _resolve_user_from_payload(payload, db)


async def get_db_with_rls(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AsyncSession:
    await set_rls_org_id(db, current_user.org_id)
    return db


def require_role(*roles: str):
    async def check_role(current_user: CurrentUser = Depends(get_current_user)):
        if current_user.role not in roles:
            raise ForbiddenError(f"This action requires one of: {', '.join(roles)}")
        return current_user

    return check_role
