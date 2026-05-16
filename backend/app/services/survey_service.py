import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import anonymize_respondent, generate_survey_token, utc_now
from app.models.models import (
    Meeting,
    MeetingParticipant,
    SurveyResponse,
)

logger = logging.getLogger(__name__)


class SurveyService:
    async def send_survey_invitations(self, meeting_id: UUID, db: AsyncSession) -> int:
        result = await db.execute(
            select(MeetingParticipant).where(
                MeetingParticipant.meeting_id == meeting_id,
                MeetingParticipant.survey_token.is_(None),
            )
        )
        participants = result.scalars().all()
        count = 0
        for p in participants:
            p.survey_token = generate_survey_token()
            p.survey_sent_at = utc_now()
            count += 1
        return count

    async def submit_response(
        self,
        meeting_id: UUID,
        token: str,
        responses: list[dict],
        db: AsyncSession,
    ) -> SurveyResponse | None:
        result = await db.execute(
            select(MeetingParticipant).where(
                MeetingParticipant.survey_token == token,
                MeetingParticipant.meeting_id == meeting_id,
            )
        )
        participant = result.scalar_one_or_none()
        if not participant:
            return None

        meeting_q = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
        meeting = meeting_q.scalar_one_or_none()
        if not meeting:
            return None

        if meeting.survey_deadline and utc_now() > meeting.survey_deadline:
            return None

        respondent_hash = anonymize_respondent(str(participant.user_id), str(meeting_id))

        existing_q = await db.execute(
            select(SurveyResponse).where(
                SurveyResponse.meeting_id == meeting_id,
                SurveyResponse.respondent_hash == respondent_hash,
            )
        )
        existing = existing_q.scalar_one_or_none()

        if existing:
            existing.responses = responses
            existing.updated_at = utc_now()
            result_entry = existing
        else:
            result_entry = SurveyResponse(
                meeting_id=meeting_id,
                respondent_hash=respondent_hash,
                responses=responses,
            )
            db.add(result_entry)
            meeting.survey_response_count += 1

        participant.survey_completed_at = utc_now()
        return result_entry

    async def get_response_rate(self, meeting_id: UUID, db: AsyncSession) -> float:
        result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
        meeting = result.scalar_one_or_none()
        if not meeting or meeting.survey_participant_count == 0:
            return 0.0
        return meeting.survey_response_count / meeting.survey_participant_count

    async def get_participant_by_token(
        self, token: str, db: AsyncSession
    ) -> MeetingParticipant | None:
        result = await db.execute(
            select(MeetingParticipant).where(MeetingParticipant.survey_token == token)
        )
        return result.scalar_one_or_none()


survey_service = SurveyService()
