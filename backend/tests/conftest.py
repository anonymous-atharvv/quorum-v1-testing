import asyncio
import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.core.jwt_utils import encode_jwt
from app.main import app

settings = get_settings()

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_quorum.db"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
test_session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    from app.main import RateLimitMiddleware

    RateLimitMiddleware.reset_buckets()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


def create_test_jwt(user_id: str, org_id: str, email: str, role: str = "admin") -> str:
    payload = {
        "type": "dev_access",
        "sub": user_id,
        "org_id": org_id,
        "email": email,
        "role": role,
        "iat": datetime.now(UTC).timestamp(),
        "exp": (datetime.now(UTC) + timedelta(hours=1)).timestamp(),
    }
    return encode_jwt(payload, settings.SECRET_KEY)


@pytest_asyncio.fixture
async def org(db_session: AsyncSession):
    from app.models.models import Organization

    org_id = uuid.uuid4()
    org = Organization(
        id=org_id,
        name="Test Corp",
        domain="test.com",
        plan="growth",
    )
    db_session.add(org)
    await db_session.commit()
    await db_session.refresh(org)
    return org


@pytest_asyncio.fixture
async def facilitator(db_session: AsyncSession, org):
    from app.models.models import User, UserRole

    user = User(
        id=uuid.uuid4(),
        org_id=org.id,
        auth0_id="auth0|facilitator",
        email="facilitator@test.com",
        display_name="Facilitator",
        role=UserRole.FACILITATOR,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def member(db_session: AsyncSession, org):
    from app.models.models import User, UserRole

    user = User(
        id=uuid.uuid4(),
        org_id=org.id,
        auth0_id="auth0|member",
        email="member@test.com",
        display_name="Member",
        role=UserRole.MEMBER,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def auth_headers(facilitator):
    token = create_test_jwt(
        str(facilitator.id),
        str(facilitator.org_id),
        facilitator.email,
        facilitator.role.value if hasattr(facilitator.role, "value") else facilitator.role,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def meeting(db_session: AsyncSession, org, facilitator):
    from datetime import UTC, datetime, timedelta

    from app.models.models import Meeting, MeetingStatus

    meeting = Meeting(
        id=uuid.uuid4(),
        org_id=org.id,
        created_by=facilitator.id,
        title="Test Meeting",
        description="A test meeting",
        scheduled_at=datetime.now(UTC) + timedelta(hours=2),
        duration_minutes=60,
        status=MeetingStatus.DRAFT,
    )
    db_session.add(meeting)
    await db_session.commit()
    await db_session.refresh(meeting)
    return meeting
