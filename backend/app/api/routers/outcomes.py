"""Quorum Outcomes Router — record decision outcomes and lessons learned."""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import CurrentUser, get_current_user, get_db_with_rls
from app.core.exceptions import NotFoundError
from app.models.models import Decision, DecisionOutcome
from app.schemas.schemas import OutcomeCreate

logger = logging.getLogger("quorum.outcomes")
router = APIRouter(prefix="/decisions/{decision_id}/outcomes", tags=["outcomes"])


@router.post("", status_code=201)
async def record_outcome(
    decision_id: UUID,
    data: OutcomeCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Record an outcome check-in for a decision."""
    from sqlalchemy import select

    result = await db.execute(
        select(Decision).where(Decision.id == decision_id, Decision.org_id == current_user.org_id)
    )
    decision = result.scalar_one_or_none()
    if not decision:
        raise NotFoundError("decision", str(decision_id))

    outcome = DecisionOutcome(
        decision_id=decision_id,
        recorded_by=current_user.user_id,
        check_in_period=data.check_in_period,
        outcome_verdict=data.outcome_verdict,
        outcome_description=data.outcome_description,
        what_we_got_right=data.what_we_got_right,
        what_we_missed=data.what_we_missed,
        key_assumptions_that_failed=data.key_assumptions_that_failed,
        prediction_accuracy_score={
            "correct": 1.0,
            "partially_correct": 0.5,
            "incorrect": 0.0,
        }.get(data.outcome_verdict),
        lessons_learned=data.lessons_learned,
    )

    # Mark the corresponding check-in as sent/completed
    if data.check_in_period == "30d":
        decision.check_in_30d_sent = True
    elif data.check_in_period == "90d":
        decision.check_in_90d_sent = True
    elif data.check_in_period == "180d":
        decision.check_in_180d_sent = True

    db.add(outcome)
    
    from app.services.audit_service import audit_service
    await audit_service.log(
        db=db,
        org_id=current_user.org_id,
        user_id=current_user.user_id,
        action="outcome_recorded",
        resource_type="decision_outcome",
        resource_id=str(outcome.id),
        metadata={
            "decision_id": str(decision_id),
            "check_in_period": data.check_in_period,
            "verdict": data.outcome_verdict
        }
    )

    await db.commit()
    await db.refresh(outcome)

    # Trigger intelligence profile refresh in background (Mock for now)
    # background_tasks.add_task(refresh_intelligence_profile, current_user.org_id)

    return {
        "id": outcome.id,
        "recorded_at": outcome.recorded_at,
        "verdict": outcome.outcome_verdict,
    }
