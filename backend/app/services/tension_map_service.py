import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import utc_now
from app.models.models import Meeting, MeetingStatus, SurveyResponse
from app.schemas.schemas import TensionMapOutput

logger = logging.getLogger(__name__)


class TensionMapService:
    async def generate(
        self,
        meeting_id: UUID,
        db: AsyncSession,
        analyst_agent=None,
    ) -> tuple[TensionMapOutput | None, str]:
        result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
        meeting = result.scalar_one_or_none()
        if not meeting:
            return None, "meeting_not_found"

        response_rate = 0.0
        if meeting.survey_participant_count > 0:
            response_rate = meeting.survey_response_count / meeting.survey_participant_count

        if response_rate < 0.30:
            return None, "insufficient_responses"

        responses_q = await db.execute(
            select(SurveyResponse).where(SurveyResponse.meeting_id == meeting_id)
        )
        responses = responses_q.scalars().all()

        if not responses:
            return None, "no_responses"

        if analyst_agent:
            output, status = await analyst_agent.generate(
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
        else:
            from app.schemas.schemas import ConsensusArea, TensionArea

            output = TensionMapOutput(
                consensus_areas=[
                    ConsensusArea(
                        topic="General Alignment",
                        agreement_score=0.7,
                        summary="The group shows reasonable alignment on key topics.",
                        confidence_average=0.7,
                    )
                ],
                tension_areas=[
                    TensionArea(
                        topic="Resource Allocation",
                        tension_score=0.6,
                        summary="Diverging views on resource priorities.",
                        perspective_a="Some prefer focusing on existing products.",
                        perspective_b="Others advocate for new initiatives.",
                        why_this_matters="Resource allocation drives execution speed.",
                        recommended_question="How should we balance investment?",
                    )
                ],
                missing_from_conversation=[],
                facilitator_opening_question="Let's explore the resource allocation question.",
                watch_list=[],
                confidence=0.5,
                confidence_caveat="Automated generation without AI analysis."
                if not analyst_agent
                else None,
            )
            status = "ok" if response_rate >= 0.50 else "low_confidence"
            if response_rate < 0.50:
                output.confidence = min(output.confidence, 0.40)
                output.confidence_caveat = (
                    f"Only {int(response_rate * 100)}% of participants responded. "
                    "This map may not represent the full group."
                )

        meeting.tension_map = output.model_dump()
        meeting.tension_map_generated_at = utc_now()
        meeting.facilitator_brief = output.facilitator_opening_question
        meeting.status = MeetingStatus.SURVEY_CLOSED

        await db.commit()
        return output, status

    async def get_tension_map(self, meeting_id: UUID, db: AsyncSession) -> dict | None:
        result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
        meeting = result.scalar_one_or_none()
        if not meeting:
            return None
        return meeting.tension_map


tension_map_service = TensionMapService()
