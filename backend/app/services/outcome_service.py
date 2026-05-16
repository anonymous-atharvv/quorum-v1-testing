import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Decision, DecisionOutcome

logger = logging.getLogger(__name__)


class OutcomeService:
    async def record_outcome(
        self,
        decision_id: UUID,
        recorded_by: UUID,
        check_in_period: str,
        outcome_verdict: str,
        outcome_description: str,
        what_we_got_right: str | None,
        what_we_missed: str | None,
        key_assumptions_that_failed: list[str],
        prediction_accuracy_score: float | None,
        lessons_learned: str | None,
        db: AsyncSession,
    ) -> DecisionOutcome:
        outcome = DecisionOutcome(
            decision_id=decision_id,
            recorded_by=recorded_by,
            check_in_period=check_in_period,
            outcome_verdict=outcome_verdict,
            outcome_description=outcome_description,
            what_we_got_right=what_we_got_right,
            what_we_missed=what_we_missed,
            key_assumptions_that_failed=key_assumptions_that_failed,
            prediction_accuracy_score=prediction_accuracy_score,
            lessons_learned=lessons_learned,
        )
        db.add(outcome)

        result = await db.execute(select(Decision).where(Decision.id == decision_id))
        decision = result.scalar_one_or_none()
        if decision:
            if check_in_period == "30d":
                decision.check_in_30d_sent = True
            elif check_in_period == "90d":
                decision.check_in_90d_sent = True
            elif check_in_period == "180d":
                decision.check_in_180d_sent = True

        await db.commit()
        await db.refresh(outcome)
        return outcome

    async def list_outcomes(self, decision_id: UUID, db: AsyncSession) -> list[DecisionOutcome]:
        result = await db.execute(
            select(DecisionOutcome)
            .where(DecisionOutcome.decision_id == decision_id)
            .order_by(DecisionOutcome.recorded_at.desc())
        )
        return list(result.scalars().all())


outcome_service = OutcomeService()
