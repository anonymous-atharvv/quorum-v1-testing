import asyncio
import uuid

from app.core.database import async_session_factory
from app.models.models import GroupIntelligenceProfile, Organization, User, UserRole


async def seed_db():
    async with async_session_factory() as session:
        # Create default org and user for development
        org_id = uuid.UUID("00000000-0000-0000-0000-000000000001")
        user_id = uuid.UUID("00000000-0000-0000-0000-000000000001")

        from sqlalchemy import select

        existing_org = (
            await session.execute(select(Organization).where(Organization.id == org_id))
        ).scalar_one_or_none()
        if existing_org:
            print("Database already seeded.")
            return

        org = Organization(id=org_id, name="Acme Corp", domain="acme.com")
        user = User(
            id=user_id,
            org_id=org_id,
            auth0_id="auth0|dev123",
            email="dev@quorum.ai",
            display_name="Admin",
            role=UserRole.ADMIN,
        )

        # Add intelligence profile
        profile = GroupIntelligenceProfile(
            org_id=org_id,
            total_decisions_tracked=47,
            decisions_with_outcomes=32,
            overall_accuracy_score=68.0,
            confidence_calibration_score=85.0,
            avg_survey_response_rate=73.0,
            hippo_frequency_score=31.0,
            groupthink_frequency_score=23.0,
            domain_accuracy={
                "Product Strategy": 82,
                "Engineering": 71,
                "Hiring": 58,
                "Budget": 74,
                "Timeline": 45,
                "Customer": 76,
            },
            identified_patterns=[
                {
                    "title": "Hiring Decisions",
                    "accuracy": "58%",
                    "description": "Your team tends to overweight cultural fit signals and underweight technical assessment depth.",
                    "type": "blind_spot",
                },
                {
                    "title": "Timeline Estimates",
                    "accuracy": "45%",
                    "description": "Consistent pattern of optimism bias. Average overrun: 34%. Your team is 2.1x more likely to underestimate than overestimate.",
                    "type": "blind_spot",
                },
                {
                    "title": "Overconfidence Pattern",
                    "accuracy": None,
                    "description": "12 decisions with high confidence (8+) that missed their targets. Strongest correlation: engineering timeline estimates.",
                    "type": "insight",
                },
            ],
            recommended_practices=[
                "Add pre-mortem step to all hiring decisions",
                "Implement timeline estimation calibration for engineering",
                "Schedule quarterly accuracy review",
            ],
        )

        session.add(org)
        session.add(user)
        session.add(profile)

        await session.commit()
    print("Database seeded with default org, user, and intelligence profile.")


if __name__ == "__main__":
    asyncio.run(seed_db())
