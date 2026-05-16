import logging
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import utc_now
from app.models.models import Decision, DecisionOutcome, GroupIntelligenceProfile

logger = logging.getLogger(__name__)


class PatternService:
    async def get_or_create_profile(
        self, org_id: UUID, db: AsyncSession
    ) -> GroupIntelligenceProfile:
        result = await db.execute(
            select(GroupIntelligenceProfile).where(GroupIntelligenceProfile.org_id == org_id)
        )
        profile = result.scalar_one_or_none()
        if not profile:
            profile = GroupIntelligenceProfile(org_id=org_id)
            db.add(profile)
            await db.flush()
        return profile

    async def refresh_profile(self, org_id: UUID, db: AsyncSession) -> GroupIntelligenceProfile:
        profile = await self.get_or_create_profile(org_id, db)

        decisions_q = await db.execute(
            select(func.count(Decision.id)).where(Decision.org_id == org_id)
        )
        total_decisions = decisions_q.scalar() or 0

        outcomes_q = await db.execute(
            select(func.count(DecisionOutcome.id))
            .join(Decision, Decision.id == DecisionOutcome.decision_id)
            .where(Decision.org_id == org_id)
        )
        decisions_with_outcomes = outcomes_q.scalar() or 0

        accuracy_q = await db.execute(
            select(func.avg(DecisionOutcome.prediction_accuracy_score))
            .join(Decision, Decision.id == DecisionOutcome.decision_id)
            .where(Decision.org_id == org_id)
        )
        avg_accuracy = accuracy_q.scalar() or 0

        domain_accuracy_q = await db.execute(
            select(Decision.domain, func.avg(DecisionOutcome.prediction_accuracy_score))
            .join(DecisionOutcome, Decision.id == DecisionOutcome.decision_id)
            .where(Decision.org_id == org_id)
            .group_by(Decision.domain)
        )
        domain_accuracy = {
            domain: round(float(acc) * 100, 1)
            for domain, acc in domain_accuracy_q.all()
            if acc is not None
        }

        profile.total_decisions_tracked = total_decisions
        profile.decisions_with_outcomes = decisions_with_outcomes
        profile.overall_accuracy_score = (
            round(float(avg_accuracy) * 100, 1) if avg_accuracy else None
        )
        profile.domain_accuracy = domain_accuracy
        profile.last_updated = utc_now()

        await db.commit()
        await db.refresh(profile)
        return profile


pattern_service = PatternService()
