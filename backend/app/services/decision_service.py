import logging
from datetime import timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import utc_now
from app.models.models import Decision, DecisionType

logger = logging.getLogger(__name__)


class DecisionService:
    async def create_decision(
        self,
        org_id: UUID,
        created_by: UUID,
        meeting_id: UUID | None,
        title: str,
        description: str,
        domain: str,
        decision_type: str,
        options_considered: list[dict],
        key_assumptions: list[dict],
        team_confidence: float | None,
        db: AsyncSession,
    ) -> Decision:
        now = utc_now()
        decision = Decision(
            org_id=org_id,
            meeting_id=meeting_id,
            created_by=created_by,
            title=title,
            description=description,
            domain=domain,
            decision_type=DecisionType(decision_type)
            if decision_type in [e.value for e in DecisionType]
            else DecisionType.OTHER,
            options_considered=options_considered,
            key_assumptions=key_assumptions,
            team_confidence=team_confidence,
            check_in_30d_at=now + timedelta(days=30),
            check_in_90d_at=now + timedelta(days=90),
            check_in_180d_at=now + timedelta(days=180),
        )
        db.add(decision)
        await db.commit()
        await db.refresh(decision)
        return decision

    async def get_decision(
        self, decision_id: UUID, org_id: UUID, db: AsyncSession
    ) -> Decision | None:
        result = await db.execute(
            select(Decision).where(
                Decision.id == decision_id,
                Decision.org_id == org_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_decisions(
        self,
        org_id: UUID,
        db: AsyncSession,
        domain: str | None = None,
        limit: int = 20,
    ) -> list[Decision]:
        query = select(Decision).where(Decision.org_id == org_id)
        if domain:
            query = query.where(Decision.domain == domain)
        query = query.order_by(Decision.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())

    async def submit_post_mortem(
        self,
        decision_id: UUID,
        org_id: UUID,
        notes: str,
        status: str,
        db: AsyncSession,
    ) -> Decision | None:
        result = await db.execute(
            select(Decision).where(
                Decision.id == decision_id,
                Decision.org_id == org_id,
            )
        )
        decision = result.scalar_one_or_none()
        if not decision:
            return None
        from app.models.models import PostMortemStatus

        decision.post_mortem_notes = notes
        decision.post_mortem_status = (
            PostMortemStatus.COMPLETED if status == "completed" else PostMortemStatus.SKIPPED
        )
        decision.post_mortem_completed_at = utc_now()
        await db.commit()
        return decision


decision_service = DecisionService()
