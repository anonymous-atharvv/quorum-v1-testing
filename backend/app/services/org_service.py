import logging
import uuid
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Organization, User

logger = logging.getLogger(__name__)


class OrgService:
    async def get_by_id(self, org_id: UUID, db: AsyncSession) -> Organization | None:
        result = await db.execute(select(Organization).where(Organization.id == org_id))
        return result.scalar_one_or_none()

    async def create(
        self,
        name: str,
        domain: str | None = None,
        plan: str = "starter",
        db: AsyncSession = None,
    ) -> Organization:
        org = Organization(
            id=uuid.uuid4(),
            name=name,
            domain=domain,
            plan=plan,
        )
        db.add(org)
        await db.flush()
        return org

    async def update_settings(
        self, org_id: UUID, updates: dict, db: AsyncSession
    ) -> Organization | None:
        org = await self.get_by_id(org_id, db)
        if not org:
            return None
        merged = {**(org.settings or {}), **updates}
        org.settings = merged
        await db.commit()
        await db.refresh(org)
        return org

    async def get_seats_used(self, org_id: UUID, db: AsyncSession) -> int:
        result = await db.execute(select(func.count(User.id)).where(User.org_id == org_id))
        return result.scalar() or 0

    async def get_intelligence_profile(self, org_id: UUID, db: AsyncSession) -> dict:
        from app.models.models import GroupIntelligenceProfile

        result = await db.execute(
            select(GroupIntelligenceProfile).where(GroupIntelligenceProfile.org_id == org_id)
        )
        profile = result.scalar_one_or_none()
        if not profile:
            return {
                "total_decisions_tracked": 0,
                "decisions_with_outcomes": 0,
                "overall_accuracy_score": None,
                "domain_accuracy": {},
                "identified_patterns": [],
                "meeting_health": {},
                "last_updated": None,
            }
        return {
            "total_decisions_tracked": profile.total_decisions_tracked,
            "decisions_with_outcomes": profile.decisions_with_outcomes,
            "overall_accuracy_score": profile.overall_accuracy_score,
            "domain_accuracy": profile.domain_accuracy or {},
            "identified_patterns": profile.identified_patterns or [],
            "meeting_health": {
                "avg_survey_response_rate": profile.avg_survey_response_rate,
                "avg_speaking_time_gini": profile.avg_speaking_time_gini,
                "hippo_frequency_score": profile.hippo_frequency_score,
                "groupthink_frequency_score": profile.groupthink_frequency_score,
            },
            "last_updated": profile.last_updated,
        }


org_service = OrgService()
