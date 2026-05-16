import logging
import uuid
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Organization, User, UserRole

logger = logging.getLogger(__name__)


class UserService:
    async def get_by_auth0_id(self, auth0_id: str, db: AsyncSession) -> User | None:
        result = await db.execute(select(User).where(User.auth0_id == auth0_id))
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: UUID, db: AsyncSession) -> User | None:
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str, org_id: UUID, db: AsyncSession) -> User | None:
        result = await db.execute(select(User).where(User.email == email, User.org_id == org_id))
        return result.scalar_one_or_none()

    async def create_user(
        self,
        org_id: UUID,
        auth0_id: str,
        email: str,
        display_name: str | None = None,
        role: UserRole = UserRole.MEMBER,
        db: AsyncSession = None,
    ) -> User:
        user = User(
            id=uuid.uuid4(),
            org_id=org_id,
            auth0_id=auth0_id,
            email=email,
            display_name=display_name or email.split("@")[0].capitalize(),
            role=role,
        )
        db.add(user)
        await db.flush()
        return user

    async def list_org_users(self, org_id: UUID, db: AsyncSession) -> list[User]:
        result = await db.execute(
            select(User).where(User.org_id == org_id).order_by(User.created_at)
        )
        return list(result.scalars().all())

    async def remove_user(self, user_id: UUID, org_id: UUID, db: AsyncSession) -> bool:
        result = await db.execute(select(User).where(User.id == user_id, User.org_id == org_id))
        user = result.scalar_one_or_none()
        if not user:
            return False
        await db.delete(user)
        await db.commit()
        return True

    async def update_profile(
        self, user_id: UUID, display_name: str | None, db: AsyncSession
    ) -> User | None:
        user = await self.get_by_id(user_id, db)
        if not user:
            return None
        if display_name is not None:
            user.display_name = display_name
        await db.commit()
        await db.refresh(user)
        return user

    async def _lookup_or_create(
        self, db: AsyncSession, auth0_id: str, email: str, name: str | None = None
    ) -> User:
        result = await db.execute(select(User).where(User.auth0_id == auth0_id))
        user = result.scalar_one_or_none()
        if user:
            return user

        org_id = uuid.uuid4()
        domain = email.split("@")[1] if "@" in email else "unknown.com"
        org = Organization(
            id=org_id,
            name=domain.split(".")[0].capitalize() + " Corp",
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
        return user

    async def get_or_create_for_auth0(
        self, db: AsyncSession, auth0_id: str, email: str, name: str | None = None
    ) -> User:
        return await self._lookup_or_create(db, auth0_id, email, name)


user_service = UserService()
