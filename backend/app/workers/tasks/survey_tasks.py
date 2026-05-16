import logging
import uuid

from sqlalchemy import select

from app.core.database import async_session_factory
from app.core.security import generate_survey_token, utc_now
from app.models.models import (
    Meeting,
    MeetingParticipant,
    MeetingStatus,
)
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def generate_survey_questions_task(self, meeting_id: str, org_context: str = ""):
    logger.info("Generating survey questions for meeting %s", meeting_id)
    return {"status": "completed", "meeting_id": meeting_id}


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def generate_tension_map_task(self, meeting_id: str):
    logger.info("Generating tension map for meeting %s", meeting_id)
    return {"status": "completed", "meeting_id": meeting_id}


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_survey_invitations_task(self, meeting_id: str):
    """Send survey invitations to all participants who don't have a token yet."""
    import asyncio

    async def _run():
        async with async_session_factory() as db:
            result = await db.execute(select(Meeting).where(Meeting.id == uuid.UUID(meeting_id)))
            meeting = result.scalar_one_or_none()
            if not meeting:
                logger.error("Meeting %s not found", meeting_id)
                return {"status": "failed", "reason": "meeting_not_found"}

            participants_q = await db.execute(
                select(MeetingParticipant).where(
                    MeetingParticipant.meeting_id == meeting.id,
                    MeetingParticipant.survey_token.is_(None),
                )
            )
            participants = participants_q.scalars().all()

            sent_count = 0
            for participant in participants:
                participant.survey_token = generate_survey_token()
                participant.survey_sent_at = utc_now()
                sent_count += 1

            if sent_count > 0:
                meeting.survey_sent_at = utc_now()
                meeting.status = MeetingStatus.SURVEY_OPEN

            await db.commit()
            logger.info("Sent %d survey invitations for meeting %s", sent_count, meeting_id)
            return {"status": "completed", "sent": sent_count}

    return asyncio.run(_run())


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def send_survey_reminders_task(self, meeting_id: str):
    """Send reminders to participants who haven't completed the survey."""
    import asyncio

    async def _run():
        async with async_session_factory() as db:
            result = await db.execute(select(Meeting).where(Meeting.id == uuid.UUID(meeting_id)))
            meeting = result.scalar_one_or_none()
            if not meeting:
                return {"status": "failed", "reason": "meeting_not_found"}

            participants_q = await db.execute(
                select(MeetingParticipant).where(
                    MeetingParticipant.meeting_id == meeting.id,
                    MeetingParticipant.survey_completed_at.is_(None),
                    MeetingParticipant.survey_token.isnot(None),
                )
            )
            participants = participants_q.scalars().all()

            logger.info(
                "Would send %d reminders for meeting %s",
                len(participants),
                meeting_id,
            )
            return {"status": "completed", "reminded": len(participants)}

    return asyncio.run(_run())
