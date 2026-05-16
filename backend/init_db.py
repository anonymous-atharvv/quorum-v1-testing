"""Initialize the database with all tables and seed data."""

import asyncio
import uuid

from app.core.config import get_settings
from app.core.database import Base, async_session_factory, engine
from app.models.models import Organization, OrgPlan, User, UserRole

settings = get_settings()


async def init_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("All tables created successfully.")

    async with async_session_factory() as session:
        org_q = await session.execute(
            __import__("sqlalchemy").select(Organization).where(Organization.name == "Quorum Demo")
        )
        if not org_q.scalar_one_or_none():
            org = Organization(
                id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
                name="Quorum Demo",
                domain="quorum.demo",
                plan=OrgPlan.GROWTH,
                seat_count=25,
            )
            session.add(org)
            await session.flush()

            demo_user = User(
                id=uuid.UUID("00000000-0000-0000-0000-000000000002"),
                org_id=org.id,
                auth0_id="auth0|demo",
                email="admin@quorum.demo",
                display_name="Demo Admin",
                role=UserRole.ADMIN,
            )
            session.add(demo_user)
            await session.commit()
            print("Seed data created: Quorum Demo org + admin user.")
        else:
            print("Seed data already exists.")

    await engine.dispose()
    print("Database initialization complete.")


if __name__ == "__main__":
    asyncio.run(init_database())
