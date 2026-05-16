import logging
from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import CurrentUser, get_current_user, get_db_with_rls
from app.core.exceptions import NotFoundError
from app.core.security import utc_now
from app.models.models import Decision, DecisionOutcome, DecisionType, PostMortemStatus
from app.schemas.schemas import (
    DecisionCreate,
    DecisionResponse,
    DecisionUpdate,
    PaginatedResponse,
    PaginationMeta,
    PostMortemSubmit,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/decisions", tags=["decisions"])


@router.post("", response_model=DecisionResponse, status_code=201)
async def create_decision(
    data: DecisionCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    now = utc_now()
    decision = Decision(
        org_id=current_user.org_id,
        meeting_id=data.meeting_id,
        created_by=current_user.user_id,
        title=data.title,
        description=data.description,
        domain=data.domain,
        decision_type=DecisionType(data.decision_type)
        if data.decision_type in [e.value for e in DecisionType]
        else DecisionType.OTHER,
        options_considered=[o.model_dump() for o in data.options_considered],
        key_assumptions=[a.model_dump() for a in data.key_assumptions],
        team_confidence=data.team_confidence,
        check_in_30d_at=now + timedelta(days=30),
        check_in_90d_at=now + timedelta(days=90),
        check_in_180d_at=now + timedelta(days=180),
    )
    db.add(decision)
    await db.flush()

    from app.services.audit_service import audit_service
    await audit_service.log(
        db=db,
        org_id=current_user.org_id,
        user_id=current_user.user_id,
        action="decision_created",
        resource_type="decision",
        resource_id=str(decision.id),
        metadata={"title": decision.title, "domain": decision.domain}
    )

    await db.commit()
    await db.refresh(decision)
    return _decision_to_response(decision)


@router.get("", response_model=PaginatedResponse)
async def list_decisions(
    domain: str | None = None,
    verdict: str | None = None,
    search: str | None = Query(None, description="Full-text search by title/description"),
    limit: int = Query(20, ge=1, le=100),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    query = (
        select(Decision)
        .options(selectinload(Decision.outcomes))
        .where(Decision.org_id == current_user.org_id)
    )
    if domain:
        query = query.where(Decision.domain == domain)
    if search:
        query = query.where(
            Decision.title.ilike(f"%{search}%") | Decision.description.ilike(f"%{search}%")
        )
    if verdict:
        query = query.where(
            Decision.outcomes.any(DecisionOutcome.outcome_verdict == verdict)
        )
    query = query.order_by(Decision.created_at.desc()).limit(limit)

    result = await db.execute(query)
    decisions = result.scalars().all()
    count_q = await db.execute(
        select(func.count(Decision.id)).where(Decision.org_id == current_user.org_id)
    )
    total = count_q.scalar() or 0

    return PaginatedResponse(
        data=[_decision_to_response(d).model_dump() for d in decisions],
        pagination=PaginationMeta(total=total, has_more=len(decisions) == limit),
    )


@router.get("/{decision_id}", response_model=DecisionResponse)
async def get_decision(
    decision_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    result = await db.execute(
        select(Decision)
        .options(selectinload(Decision.outcomes))
        .where(
            Decision.id == decision_id,
            Decision.org_id == current_user.org_id,
        )
    )
    decision = result.scalar_one_or_none()
    if not decision:
        raise NotFoundError("decision", str(decision_id))
    return _decision_to_response(decision)


@router.patch("/{decision_id}", response_model=DecisionResponse)
async def update_decision(
    decision_id: UUID,
    data: DecisionUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    result = await db.execute(
        select(Decision)
        .options(selectinload(Decision.outcomes))
        .where(Decision.id == decision_id, Decision.org_id == current_user.org_id)
    )
    decision = result.scalar_one_or_none()
    if not decision:
        raise NotFoundError("decision", str(decision_id))

    if data.title is not None:
        decision.title = data.title
    if data.description is not None:
        decision.description = data.description
    if data.domain is not None:
        decision.domain = data.domain
    if data.decision_type is not None:
        decision.decision_type = DecisionType(data.decision_type) if data.decision_type in [e.value for e in DecisionType] else DecisionType.OTHER
    if data.options_considered is not None:
        decision.options_considered = [o.model_dump() for o in data.options_considered]
    if data.key_assumptions is not None:
        decision.key_assumptions = [a.model_dump() for a in data.key_assumptions]
    if data.team_confidence is not None:
        decision.team_confidence = data.team_confidence

    decision.updated_at = utc_now()
    await db.commit()
    await db.refresh(decision)
    return _decision_to_response(decision)


@router.post("/{decision_id}/post-mortem")
async def submit_post_mortem(
    decision_id: UUID,
    data: PostMortemSubmit,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    from app.intelligence.agents.factory import AgentFactory

    result = await db.execute(
        select(Decision)
        .where(Decision.id == decision_id, Decision.org_id == current_user.org_id)
        .options(selectinload(Decision.meeting))
    )
    decision = result.scalar_one_or_none()
    if not decision:
        raise NotFoundError("decision", str(decision_id))

    ai_generated_notes = None
    try:
        agent = AgentFactory.get_post_mortem_generator()
        output = await agent.generate(
            meeting_title=decision.meeting.title if decision.meeting else decision.title,
            decisions=[
                {
                    "title": decision.title,
                    "description": decision.description,
                    "options_considered": decision.options_considered or [],
                    "key_assumptions": decision.key_assumptions or [],
                    "team_confidence": decision.team_confidence,
                }
            ],
            tension_map=decision.meeting.tension_map if decision.meeting else None,
            live_events=[],
            duration_minutes=decision.meeting.duration_minutes if decision.meeting else 60,
            survey_response_rate=(
                decision.meeting.survey_response_count
                / max(decision.meeting.survey_participant_count, 1)
            )
            if decision.meeting
            else 0,
        )
        ai_generated_notes = output.executive_summary if output else None
    except Exception as e:
        logger.error("AI post-mortem generation failed: %s", e)

    decision.post_mortem_notes = ai_generated_notes or data.notes
    decision.post_mortem_status = (
        PostMortemStatus.COMPLETED if data.status == "completed" else PostMortemStatus.SKIPPED
    )
    decision.post_mortem_completed_at = utc_now()
    await db.commit()
    return {"updated": True, "ai_generated": ai_generated_notes is not None}


@router.get("/{decision_id}/audit-log")
async def export_decision_audit(
    decision_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Export the audit trail for a specific decision."""
    from app.models.models import AuditLog

    # Query audit logs related to this decision
    # (In a real app, resource_id would be the decision_id)
    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.org_id == current_user.org_id, AuditLog.resource_id == str(decision_id))
        .order_by(AuditLog.created_at.desc())
    )
    logs = result.scalars().all()

    return [
        {
            "id": log.id,
            "action": log.action,
            "created_at": log.created_at,
            "metadata": log.metadata_,
        }
        for log in logs
    ]


@router.get("/similar/{decision_id}")
async def find_similar_decisions(
    decision_id: UUID,
    top_k: int = Query(5, ge=1, le=20),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Find semantically similar decisions using Pinecone vector search."""
    result = await db.execute(
        select(Decision).where(Decision.id == decision_id, Decision.org_id == current_user.org_id)
    )
    decision = result.scalar_one_or_none()
    if not decision:
        raise NotFoundError("decision", str(decision_id))

    from app.services.embedding_service import embedding_service
    from app.services.pinecone_service import pinecone_service

    text = f"{decision.title} {decision.description or ''} {' '.join(decision.options_considered or [])}"
    emb = await embedding_service.embed_one(text)
    similar = await pinecone_service.search_similar(emb, top_k=top_k)
    return {"data": similar}


def _decision_to_response(decision: Decision) -> DecisionResponse:
    outcomes = []
    try:
        if hasattr(decision, "outcomes") and decision.outcomes:
            outcomes = [
                {
                    "id": str(o.id),
                    "recorded_at": o.recorded_at.isoformat(),
                    "check_in_period": o.check_in_period,
                    "outcome_verdict": o.outcome_verdict,
                    "outcome_description": o.outcome_description,
                    "prediction_accuracy_score": o.prediction_accuracy_score,
                }
                for o in (decision.outcomes or [])
            ]
    except Exception:
        outcomes = []

    return DecisionResponse(
        id=decision.id,
        meeting_id=decision.meeting_id,
        title=decision.title,
        description=decision.description,
        domain=decision.domain,
        decision_type=decision.decision_type.value
        if hasattr(decision.decision_type, "value")
        else decision.decision_type,
        team_confidence=decision.team_confidence,
        options_considered=decision.options_considered or [],
        key_assumptions=decision.key_assumptions or [],
        dissenting_views=decision.dissenting_views or [],
        post_mortem_status=decision.post_mortem_status.value
        if hasattr(decision.post_mortem_status, "value")
        else decision.post_mortem_status,
        post_mortem_notes=decision.post_mortem_notes,
        check_in_30d_at=decision.check_in_30d_at,
        check_in_90d_at=decision.check_in_90d_at,
        check_in_180d_at=decision.check_in_180d_at,
        created_at=decision.created_at,
        outcomes=outcomes,
    )
