import logging
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import CurrentUser, get_current_user, get_db_with_rls
from app.core.database import get_db
from app.core.exceptions import NotFoundError, ValidationError
from app.core.security import anonymize_respondent, utc_now
from app.models.models import Meeting, MeetingParticipant, MeetingStatus, SurveyResponse
from app.schemas.schemas import (
    MeetingResponse,
    SurveyGenerateResponse,
    SurveyStatusResponse,
    SurveySubmit,
    SurveySubmitResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/meetings/{meeting_id}/survey", tags=["surveys"])


@router.get("")
async def get_survey(
    meeting_id: UUID,
    token: str,
    db: AsyncSession = Depends(get_db),
):
    """Get survey questions for a participant via token link (no auth required)."""
    result = await db.execute(
        select(MeetingParticipant).where(MeetingParticipant.survey_token == token)
    )
    participant = result.scalar_one_or_none()
    if not participant or str(participant.meeting_id) != str(meeting_id):
        raise NotFoundError("survey", token)

    meeting_q = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = meeting_q.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))

    return {
        "meeting_title": meeting.title,
        "meeting_description": meeting.description or "",
        "deadline": meeting.survey_deadline,
        "questions": meeting.generated_questions or [],
        "already_submitted": participant.survey_completed_at is not None,
    }


@router.post("/generate", response_model=SurveyGenerateResponse, status_code=202)
async def generate_survey(
    meeting_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    from app.intelligence.agents.factory import AgentFactory

    result = await db.execute(
        select(Meeting).where(Meeting.id == meeting_id, Meeting.org_id == current_user.org_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))

    # In a real production app, this would be a background task.
    # For this MVP/God-tier demo, we'll run it inline to show immediate results.
    designer = AgentFactory.get_survey_designer()
    output = await designer.generate(
        meeting_title=meeting.title,
        meeting_description=meeting.description or "",
        agenda_items=meeting.agenda_items,
    )

    job_id = uuid4()
    meeting.status = MeetingStatus.SURVEY_OPEN
    meeting.survey_sent_at = utc_now()
    meeting.generated_questions = [q.model_dump() for q in output.questions]

    await db.commit()

    return SurveyGenerateResponse(job_id=job_id, status="completed", estimated_seconds=0)


@router.post("/respond", response_model=SurveySubmitResponse, status_code=201)
async def submit_response(
    meeting_id: UUID,
    data: SurveySubmit,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(MeetingParticipant).where(MeetingParticipant.survey_token == data.token)
    )
    participant = result.scalar_one_or_none()
    if not participant or str(participant.meeting_id) != str(meeting_id):
        raise NotFoundError("survey", data.token)

    meeting_q = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = meeting_q.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))
    if meeting.survey_deadline and utc_now() > meeting.survey_deadline:
        raise ValidationError("Survey deadline has passed")

    respondent_hash = anonymize_respondent(str(participant.user_id), str(meeting_id))

    existing_q = await db.execute(
        select(SurveyResponse).where(
            SurveyResponse.meeting_id == meeting_id,
            SurveyResponse.respondent_hash == respondent_hash,
        )
    )
    existing = existing_q.scalar_one_or_none()

    if existing:
        existing.responses = [r.model_dump() for r in data.responses]
        existing.updated_at = utc_now()
    else:
        db.add(
            SurveyResponse(
                meeting_id=meeting_id,
                respondent_hash=respondent_hash,
                responses=[r.model_dump() for r in data.responses],
            )
        )
        meeting.survey_response_count += 1

    participant.survey_completed_at = utc_now()
    await db.commit()

    return SurveySubmitResponse(submitted=True, can_update_until=meeting.survey_deadline)


@router.get("/status", response_model=SurveyStatusResponse)
async def get_survey_status(
    meeting_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    result = await db.execute(
        select(Meeting).where(Meeting.id == meeting_id, Meeting.org_id == current_user.org_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))

    rate = meeting.survey_response_count / max(meeting.survey_participant_count, 1)
    return SurveyStatusResponse(
        response_count=meeting.survey_response_count,
        participant_count=meeting.survey_participant_count,
        response_rate=round(rate, 2),
        deadline=meeting.survey_deadline,
        meets_threshold=rate >= 0.50,
    )


@router.post("/tension-map", response_model=MeetingResponse)
async def generate_tension_map(
    meeting_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Analyze survey responses and generate the Tension Map."""
    from app.api.routers.meetings import _meeting_to_response
    from app.intelligence.agents.factory import AgentFactory

    result = await db.execute(
        select(Meeting).where(Meeting.id == meeting_id, Meeting.org_id == current_user.org_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))

    # Fetch survey responses
    responses_q = await db.execute(
        select(SurveyResponse).where(SurveyResponse.meeting_id == meeting_id)
    )
    responses = responses_q.scalars().all()

    if not responses:
        raise ValidationError("Cannot generate tension map without survey responses")

    response_rate = meeting.survey_response_count / max(meeting.survey_participant_count, 1)
    analyst = AgentFactory.get_tension_analyst()
    output, status = await analyst.generate(
        meeting_context={
            "title": meeting.title,
            "description": meeting.description or "",
            "scheduled_at": meeting.scheduled_at.isoformat(),
            "duration_minutes": meeting.duration_minutes,
        },
        question_set=meeting.generated_questions or [],
        responses=[
            {
                "respondent_hash": r.respondent_hash,
                "responses": r.responses,
            }
            for r in responses
        ],
        response_rate=response_rate,
    )
    if status == "insufficient_responses" or output is None:
        raise ValidationError(
            "At least 30% survey participation is required to generate a tension map"
        )

    meeting.tension_map = output.model_dump()
    meeting.tension_map_generated_at = utc_now()
    meeting.facilitator_brief = output.facilitator_opening_question
    meeting.status = MeetingStatus.SURVEY_CLOSED

    await db.commit()
    await db.refresh(meeting)

    return _meeting_to_response(meeting)
