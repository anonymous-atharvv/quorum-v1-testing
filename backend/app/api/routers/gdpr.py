import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import CurrentUser, get_current_user, get_db_with_rls, require_role
from app.core.exceptions import NotFoundError
from app.models.models import (
    AuditLog,
    Decision,
    DecisionOutcome,
    GroupIntelligenceProfile,
    IntelligenceAlert,
    LiveMeetingSession,
    LiveTranscriptChunk,
    Meeting,
    MeetingParticipant,
    Organization,
    SurveyResponse,
    User,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/gdpr", tags=["gdpr"])


@router.get("/export")
async def export_org_data(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    org_id = current_user.org_id

    org_result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = org_result.scalar_one_or_none()
    if not org:
        raise NotFoundError("organization", str(org_id))

    meetings_result = await db.execute(
        select(Meeting).where(Meeting.org_id == org_id)
    )
    meetings = meetings_result.scalars().all()

    decisions_result = await db.execute(
        select(Decision).where(Decision.org_id == org_id).options(selectinload(Decision.outcomes))
    )
    decisions = decisions_result.scalars().all()

    users_result = await db.execute(select(User).where(User.org_id == org_id))
    users = users_result.scalars().all()

    survey_responses_result = await db.execute(
        select(SurveyResponse).where(
            SurveyResponse.meeting_id.in_(select(Meeting.id).where(Meeting.org_id == org_id))
        )
    )
    survey_responses = survey_responses_result.scalars().all()

    sessions_result = await db.execute(
        select(LiveMeetingSession).where(
            LiveMeetingSession.meeting_id.in_(select(Meeting.id).where(Meeting.org_id == org_id))
        )
    )
    sessions = sessions_result.scalars().all()

    return {
        "export_date": datetime.now(UTC).isoformat(),
        "org_id": str(org_id),
        "organization": {
            "name": org.name,
            "domain": org.domain,
            "plan": str(org.plan),
            "settings": org.settings,
            "created_at": org.created_at.isoformat(),
        },
        "users": [
            {
                "id": str(u.id),
                "email": u.email,
                "display_name": u.display_name,
                "role": str(u.role),
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ],
        "meetings": [
            {
                "id": str(m.id),
                "title": m.title,
                "description": m.description,
                "scheduled_at": m.scheduled_at.isoformat(),
                "duration_minutes": m.duration_minutes,
                "status": str(m.status),
                "tags": m.tags or [],
                "survey_response_count": m.survey_response_count,
                "survey_participant_count": m.survey_participant_count,
                "tension_map_generated_at": m.tension_map_generated_at.isoformat() if m.tension_map_generated_at else None,
                "created_at": m.created_at.isoformat(),
            }
            for m in meetings
        ],
        "decisions": [
            {
                "id": str(d.id),
                "title": d.title,
                "description": d.description,
                "domain": d.domain,
                "decision_type": str(d.decision_type),
                "team_confidence": d.team_confidence,
                "options_considered": d.options_considered or [],
                "key_assumptions": d.key_assumptions or [],
                "post_mortem_notes": d.post_mortem_notes,
                "post_mortem_status": str(d.post_mortem_status),
                "outcomes": [
                    {
                        "check_in_period": o.check_in_period,
                        "outcome_verdict": o.outcome_verdict,
                        "outcome_description": o.outcome_description,
                        "prediction_accuracy_score": o.prediction_accuracy_score,
                        "lessons_learned": o.lessons_learned,
                        "recorded_at": o.recorded_at.isoformat(),
                    }
                    for o in (d.outcomes or [])
                ],
                "created_at": d.created_at.isoformat(),
            }
            for d in decisions
        ],
        "survey_responses": [
            {
                "id": str(sr.id),
                "meeting_id": str(sr.meeting_id),
                "respondent_hash": sr.respondent_hash,
                "responses": sr.responses,
                "submitted_at": sr.submitted_at.isoformat(),
            }
            for sr in survey_responses
        ],
        "live_sessions": [
            {
                "id": str(s.id),
                "meeting_id": str(s.meeting_id),
                "started_at": s.started_at.isoformat(),
                "ended_at": s.ended_at.isoformat() if s.ended_at else None,
                "status": str(s.status),
            }
            for s in sessions
        ],
    }


@router.delete("/erase", status_code=204)
async def erase_org_data(
    current_user: CurrentUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_with_rls),
):
    org_id = current_user.org_id

    log_entry = AuditLog(
        org_id=org_id,
        user_id=current_user.user_id,
        action="gdpr_erase",
        resource_type="organization",
        resource_id=str(org_id),
        metadata_={"reason": "GDPR data erasure request"},
    )
    db.add(log_entry)
    await db.flush()

    await db.execute(
        delete(DecisionOutcome).where(
            DecisionOutcome.decision_id.in_(select(Decision.id).where(Decision.org_id == org_id))
        )
    )

    sessions_q = await db.execute(
        select(LiveMeetingSession.id).where(
            LiveMeetingSession.meeting_id.in_(select(Meeting.id).where(Meeting.org_id == org_id))
        )
    )
    session_ids = [row[0] for row in sessions_q.all()]
    if session_ids:
        await db.execute(
            delete(IntelligenceAlert).where(IntelligenceAlert.session_id.in_(session_ids))
        )
        await db.execute(
            delete(LiveTranscriptChunk).where(LiveTranscriptChunk.session_id.in_(session_ids))
        )
        await db.execute(delete(LiveMeetingSession).where(LiveMeetingSession.id.in_(session_ids)))

    await db.execute(
        delete(SurveyResponse).where(
            SurveyResponse.meeting_id.in_(select(Meeting.id).where(Meeting.org_id == org_id))
        )
    )
    await db.execute(
        delete(MeetingParticipant).where(
            MeetingParticipant.meeting_id.in_(select(Meeting.id).where(Meeting.org_id == org_id))
        )
    )
    await db.execute(delete(Meeting).where(Meeting.org_id == org_id))
    await db.execute(delete(Decision).where(Decision.org_id == org_id))
    await db.execute(delete(User).where(User.org_id == org_id))
    await db.execute(
        delete(GroupIntelligenceProfile).where(GroupIntelligenceProfile.org_id == org_id)
    )
    await db.execute(delete(Organization).where(Organization.id == org_id))

    await db.commit()
