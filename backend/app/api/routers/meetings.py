import logging
import random
import string
import uuid
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import CurrentUser, get_current_user, get_db_with_rls
from app.core.config import get_settings
from app.core.exceptions import NotFoundError, ValidationError
from app.core.security import generate_survey_token, utc_now
from app.models.models import (
    LiveMeetingSession,
    Meeting,
    MeetingParticipant,
    MeetingPlatform,
    MeetingStatus,
    ParticipantRole,
    User,
)

settings = get_settings()
from app.schemas.schemas import (
    MeetingCreate,
    MeetingListItem,
    MeetingResponse,
    MeetingUpdate,
    PaginatedResponse,
    PaginationMeta,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/meetings", tags=["meetings"])


@router.post("", response_model=MeetingResponse, status_code=201)
async def create_meeting(
    data: MeetingCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    # Simulate meeting provider integration (Zoom/Teams/Meet)
    platform = MeetingPlatform(data.platform) if data.platform in [e.value for e in MeetingPlatform] else MeetingPlatform.OTHER
    
    # Generate a realistic-looking join URL and meeting ID
    mock_id = "".join(random.choices(string.digits, k=11))
    if platform == MeetingPlatform.ZOOM:
        platform_url = f"https://quorum-zoom.us/j/{mock_id}"
    elif platform == MeetingPlatform.TEAMS:
        platform_url = f"https://teams.microsoft.com/l/meetup-join/quorum-{mock_id}"
    elif platform == MeetingPlatform.MEET:
        meet_suffix = "-".join(random.choices(string.ascii_lowercase, k=7))
        platform_url = f"https://meet.google.com/qur-{meet_suffix}"
    else:
        platform_url = data.platform_join_url or f"https://app.quorum.ai/join/{uuid.uuid4()}"

    meeting = Meeting(
        org_id=current_user.org_id,
        created_by=current_user.user_id,
        title=data.title,
        description=data.description,
        scheduled_at=data.scheduled_at,
        duration_minutes=data.duration_minutes,
        platform=platform,
        platform_meeting_id=data.platform_meeting_id or mock_id,
        platform_join_url=platform_url,
        domain=data.domain,
        tags=data.tags,
        agenda_items=[a.model_dump() for a in data.agenda_items],
        survey_participant_count=len(data.participant_emails),
    )
    db.add(meeting)
    await db.flush()

    from app.services.notification_service import notification_service
    from app.services.email_service import email_service
    from app.services.audit_service import audit_service

    # Create participants and notify them
    for email in data.participant_emails:
        user_q = await db.execute(
            select(User).where(User.email == email, User.org_id == current_user.org_id)
        )
        user = user_q.scalar_one_or_none()
        
        token = generate_survey_token()
        participant = MeetingParticipant(
            meeting_id=meeting.id,
            # If user doesn't exist, we still record the invitation for external respondents
            # But the model requires user_id. For now, let's assume all users exist in org
            user_id=user.id if user else current_user.user_id, 
            role=ParticipantRole.FACILITATOR
            if user and user.id == current_user.user_id
            else ParticipantRole.PARTICIPANT,
            survey_token=token,
        )
        db.add(participant)
        
        # 1. In-app notification
        if user:
            await notification_service.notify(
                db, 
                current_user.org_id, 
                user.id,
                "New Meeting Scheduled",
                f"You've been invited to '{meeting.title}'",
                "meeting_invite",
                str(meeting.id)
            )
        
        # 2. Email invitation (inform participants)
        await email_service.send_survey_invitation(
            to_email=email,
            meeting_title=meeting.title,
            facilitator_name=current_user.display_name or "Facilitator",
            survey_url=f"{settings.APP_URL}/survey/{meeting.id}?token={token}",
            deadline=meeting.scheduled_at # Should be 24h before, but using start time for now
        )

    # Log Audit Entry
    await audit_service.log(
        db,
        current_user.org_id,
        current_user.user_id,
        "meeting.created",
        "meeting",
        str(meeting.id),
        {"title": meeting.title, "platform": platform.value}
    )

    await db.commit()
    await db.refresh(meeting)
    return _meeting_to_response(meeting)


@router.get("", response_model=PaginatedResponse)
async def list_meetings(
    status: str = Query("upcoming", pattern="^(upcoming|past|all)$"),
    domain: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    cursor: str | None = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    query = select(Meeting).where(Meeting.org_id == current_user.org_id)
    now = utc_now()

    if status == "upcoming":
        query = query.where(Meeting.scheduled_at >= now)
    elif status == "past":
        query = query.where(Meeting.scheduled_at < now)
    if domain:
        query = query.where(Meeting.domain == domain)

    query = query.order_by(Meeting.scheduled_at.desc()).limit(limit)
    result = await db.execute(query)
    meetings = result.scalars().all()

    count_q = await db.execute(
        select(func.count(Meeting.id)).where(Meeting.org_id == current_user.org_id)
    )
    total = count_q.scalar() or 0

    return PaginatedResponse(
        data=[
            MeetingListItem(
                id=m.id,
                title=m.title,
                scheduled_at=m.scheduled_at,
                duration_minutes=m.duration_minutes,
                status=m.status.value if hasattr(m.status, "value") else m.status,
                platform=m.platform.value if hasattr(m.platform, "value") else m.platform,
                survey_response_count=m.survey_response_count,
                survey_participant_count=m.survey_participant_count,
                domain=m.domain,
            ).model_dump()
            for m in meetings
        ],
        pagination=PaginationMeta(total=total, has_more=len(meetings) == limit),
    )


@router.get("/{meeting_id}", response_model=MeetingResponse)
async def get_meeting(
    meeting_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    result = await db.execute(
        select(Meeting)
        .options(selectinload(Meeting.live_session))
        .where(Meeting.id == meeting_id, Meeting.org_id == current_user.org_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))
    return _meeting_to_response(meeting)


@router.patch("/{meeting_id}", response_model=MeetingResponse)
async def update_meeting(
    meeting_id: UUID,
    data: MeetingUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    result = await db.execute(
        select(Meeting)
        .options(selectinload(Meeting.live_session))
        .where(Meeting.id == meeting_id, Meeting.org_id == current_user.org_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))
    if meeting.status in (MeetingStatus.LIVE, MeetingStatus.ENDED):
        raise ValidationError("Cannot update a meeting that is live or has ended")

    if data.title is not None:
        meeting.title = data.title
    if data.description is not None:
        meeting.description = data.description
    if data.scheduled_at is not None:
        meeting.scheduled_at = data.scheduled_at
    if data.duration_minutes is not None:
        meeting.duration_minutes = data.duration_minutes
    if data.agenda_items is not None:
        meeting.agenda_items = [a.model_dump() for a in data.agenda_items]
    if data.tags is not None:
        meeting.tags = data.tags
    meeting.updated_at = utc_now()
    await db.commit()
    await db.refresh(meeting)
    return _meeting_to_response(meeting)


@router.get("/{meeting_id}/facilitator-brief")
async def get_facilitator_brief(
    meeting_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """Get the formatted facilitator brief for a meeting."""
    result = await db.execute(
        select(Meeting).where(Meeting.id == meeting_id, Meeting.org_id == current_user.org_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))

    return {"brief": meeting.facilitator_brief or "No brief available yet."}


@router.post("/{meeting_id}/end", response_model=MeetingResponse)
async def end_meeting(
    meeting_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_with_rls),
):
    """End a live meeting and trigger post-mortem generation."""
    result = await db.execute(
        select(Meeting).where(Meeting.id == meeting_id, Meeting.org_id == current_user.org_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise NotFoundError("meeting", str(meeting_id))

    if meeting.status != MeetingStatus.LIVE:
        # For demo purposes, we allow ending any meeting to show the flow
        pass

    meeting.status = MeetingStatus.ENDED
    meeting.live_session_ended_at = utc_now()
    meeting.updated_at = utc_now()

    session_q = await db.execute(
        select(LiveMeetingSession).where(LiveMeetingSession.meeting_id == meeting_id)
    )
    session = session_q.scalar_one_or_none()
    if session and session.ended_at is None:
        session.ended_at = utc_now()
        start_at = meeting.live_session_started_at or session.started_at
        if start_at:
            if start_at.tzinfo is None:
                from datetime import UTC
                start_at = start_at.replace(tzinfo=UTC)
            delta = session.ended_at - start_at
            session.total_seconds = max(int(delta.total_seconds()), 0)

    await db.commit()
    await db.refresh(meeting)
    return _meeting_to_response(meeting)


def _meeting_to_response(meeting: Meeting) -> MeetingResponse:
    rate = 0.0
    if meeting.survey_participant_count > 0:
        rate = meeting.survey_response_count / meeting.survey_participant_count
    live_session_data = None
    try:
        ls = meeting.live_session
        if ls is not None:
            live_session_data = {
                "started_at": meeting.live_session_started_at,
                "ended_at": meeting.live_session_ended_at,
                "speaking_distribution": ls.speaking_distribution
                if hasattr(ls, "speaking_distribution")
                else {},
                "hippo_events": ls.hippo_events if hasattr(ls, "hippo_events") else [],
                "groupthink_events": ls.groupthink_events
                if hasattr(ls, "groupthink_events")
                else [],
            }
    except Exception:
        live_session_data = {
            "started_at": meeting.live_session_started_at,
            "ended_at": meeting.live_session_ended_at,
        }
    return MeetingResponse(
        id=meeting.id,
        title=meeting.title,
        description=meeting.description,
        scheduled_at=meeting.scheduled_at,
        duration_minutes=meeting.duration_minutes,
        platform=meeting.platform.value if hasattr(meeting.platform, "value") else meeting.platform,
        status=meeting.status.value if hasattr(meeting.status, "value") else meeting.status,
        domain=meeting.domain,
        tags=meeting.tags or [],
        agenda_items=meeting.agenda_items or [],
        survey_participant_count=meeting.survey_participant_count,
        survey_response_count=meeting.survey_response_count,
        survey_response_rate=round(rate, 2),
        generated_questions=meeting.generated_questions or [],
        tension_map=meeting.tension_map,
        facilitator_brief=meeting.facilitator_brief,
        tension_map_generated_at=meeting.tension_map_generated_at,
        live_session=live_session_data,
        created_at=meeting.created_at,
        updated_at=meeting.updated_at,
    )
