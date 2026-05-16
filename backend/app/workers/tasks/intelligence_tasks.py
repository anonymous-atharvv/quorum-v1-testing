import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.database import async_session_factory
from app.intelligence.agents.factory import AgentFactory
from app.models.models import Decision, GroupIntelligenceProfile, Meeting, Organization, User
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def run_pattern_detection_task(self, org_id: str | None = None):
    """Weekly pattern detection across all orgs via PatternDetectorAgent."""
    logger.info("Running pattern detection for org %s", org_id or "ALL")

    async def _run():
        async with async_session_factory() as db:
            if org_id:
                org_ids = [uuid.UUID(org_id)]
            else:
                orgs_q = await db.execute(select(Organization.id))
                org_ids = [row[0] for row in orgs_q.all()]

            detector = AgentFactory.get_pattern_detector()
            results = []

            for oid in org_ids:
                decisions_q = await db.execute(select(Decision).where(Decision.org_id == oid))
                decisions = decisions_q.scalars().all()
                if len(decisions) < 5:
                    results.append({"org_id": str(oid), "decisions": len(decisions), "skipped": True})
                    continue

                profile_q = await db.execute(
                    select(GroupIntelligenceProfile).where(GroupIntelligenceProfile.org_id == oid)
                )
                profile = profile_q.scalar_one_or_none()

                try:
                    patterns = await detector.detect(decisions, profile)
                    logger.info("Org %s: %d patterns detected", oid, len(patterns or []))
                    results.append({"org_id": str(oid), "decisions": len(decisions), "patterns": len(patterns or [])})
                except Exception as e:
                    logger.error("Pattern detection failed for org %s: %s", oid, e)
                    results.append({"org_id": str(oid), "decisions": len(decisions), "error": str(e)})

            return {"status": "completed", "orgs_processed": len(results), "results": results}

    return asyncio.run(_run())


@celery_app.task(bind=True, max_retries=3)
def run_outcome_check_in_task(self, decision_id: str | None = None):
    """Daily check: find due check-ins and send notifications."""
    logger.info("Running outcome check-in for decision %s", decision_id or "ALL")

    async def _run():
        async with async_session_factory() as db:
            now = datetime.now(UTC)

            if decision_id:
                q = await db.execute(select(Decision).where(Decision.id == uuid.UUID(decision_id)))
                decisions = [q.scalar_one_or_none()] if q.scalar_one_or_none() else []
            else:
                q = await db.execute(
                    select(Decision).where(
                        ((Decision.check_in_30d_at <= now) & (Decision.check_in_30d_sent == False))
                        | ((Decision.check_in_90d_at <= now) & (Decision.check_in_90d_sent == False))
                        | ((Decision.check_in_180d_at <= now) & (Decision.check_in_180d_sent == False))
                    )
                )
                decisions = q.scalars().all()

            due_count = 0
            for decision in decisions:
                due_count += 1
                periods = []
                if decision.check_in_30d_at and not decision.check_in_30d_sent and decision.check_in_30d_at <= now:
                    periods.append("30d")
                if decision.check_in_90d_at and not decision.check_in_90d_sent and decision.check_in_90d_at <= now:
                    periods.append("90d")
                if decision.check_in_180d_at and not decision.check_in_180d_sent and decision.check_in_180d_at <= now:
                    periods.append("180d")

                org_q = await db.execute(select(Organization).where(Organization.id == decision.org_id))
                org = org_q.scalar_one_or_none()
                slack_url = (org.settings or {}).get("slack_webhook_url") if org else None

                for period in periods:
                    logger.info("Due check-in for decision %s period %s", decision.id, period)
                    if slack_url:
                        from app.services.slack_service import slack_service
                        await slack_service.send_outcome_due(
                            slack_url, decision.title, period, f"https://quorum.ai/decisions/{decision.id}"
                        )

            return {"status": "completed", "due_checkins": due_count}

    return asyncio.run(_run())


@celery_app.task(bind=True, max_retries=3)
def cleanup_expired_data_task(self):
    """Daily cleanup of expired meeting data and audio recordings."""
    logger.info("Running expired data cleanup")

    async def _run():
        async with async_session_factory() as db:
            from app.models.models import LiveMeetingSession

            cutoff = datetime.now(UTC) - timedelta(days=30)
            expired_q = await db.execute(
                select(LiveMeetingSession).where(
                    LiveMeetingSession.ended_at.isnot(None),
                    LiveMeetingSession.ended_at < cutoff,
                )
            )
            expired = expired_q.scalars().all()
            for session in expired:
                await db.delete(session)
            await db.commit()
            return {"status": "completed", "expired_sessions": len(expired), "deleted": len(expired)}

    return asyncio.run(_run())


@celery_app.task(bind=True, max_retries=3)
def generate_survey_questions_task(self, meeting_id: str):
    """Generate survey questions for a meeting via SurveyDesignerAgent."""
    logger.info("Generating survey questions for meeting %s", meeting_id)

    async def _run():
        async with async_session_factory() as db:
            q = await db.execute(select(Meeting).where(Meeting.id == uuid.UUID(meeting_id)))
            meeting = q.scalar_one_or_none()
            if not meeting:
                return {"status": "error", "message": "Meeting not found"}

            designer = AgentFactory.get_survey_designer()
            try:
                result = await designer.generate(
                    meeting_title=meeting.title,
                    meeting_description=meeting.description or "",
                    agenda_items=meeting.agenda_items or [],
                    org_context=(meeting.organization.settings or {}).get("ai_context", "") if meeting.organization else "",
                    past_tension_patterns=[],
                )
                
                meeting.generated_questions = [q.model_dump() for q in result.questions]
                meeting.status = "survey_open"
                await db.commit()
                
                logger.info("Survey generated for meeting %s: %d questions", meeting_id, len(result.questions or []))
                return {"status": "completed", "meeting_id": meeting_id, "questions": len(result.questions or [])}
            except Exception as e:
                logger.error("Survey generation failed for meeting %s: %s", meeting_id, e)
                return {"status": "error", "message": str(e)}

    return asyncio.run(_run())


@celery_app.task(bind=True, max_retries=3)
def generate_tension_map_task(self, meeting_id: str):
    """Generate tension map for a meeting via TensionAnalystAgent."""
    logger.info("Generating tension map for meeting %s", meeting_id)

    async def _run():
        async with async_session_factory() as db:
            from app.models.models import SurveyResponse, MeetingStatus

            q = await db.execute(select(Meeting).where(Meeting.id == uuid.UUID(meeting_id)))
            meeting = q.scalar_one_or_none()
            if not meeting:
                return {"status": "error", "message": "Meeting not found"}

            responses_q = await db.execute(
                select(SurveyResponse).where(SurveyResponse.meeting_id == meeting.id)
            )
            responses = responses_q.scalars().all()
            
            response_rate = meeting.survey_response_count / max(meeting.survey_participant_count, 1)

            analyst = AgentFactory.get_tension_analyst()
            try:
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
                
                if output:
                    meeting.tension_map = output.model_dump()
                    meeting.tension_map_generated_at = datetime.now(UTC)
                    meeting.facilitator_brief = output.facilitator_opening_question
                    meeting.status = MeetingStatus.SURVEY_CLOSED
                    await db.commit()
                
                logger.info("Tension map generated for meeting %s (status=%s)", meeting_id, status)
                return {"status": "completed", "meeting_id": meeting_id, "output_status": status}
            except Exception as e:
                logger.error("Tension map generation failed for meeting %s: %s", meeting_id, e)
                return {"status": "error", "message": str(e)}

    return asyncio.run(_run())


@celery_app.task(bind=True, max_retries=3)
def index_decisions_task(self, org_id: str):
    """Index all decisions for an org in Pinecone."""
    logger.info("Indexing decisions for org %s", org_id)

    async def _run():
        async with async_session_factory() as db:
            from app.models.models import Decision

            q = await db.execute(select(Decision).where(Decision.org_id == uuid.UUID(org_id)))
            decisions = q.scalars().all()

            from app.services.embedding_service import embedding_service
            from app.services.pinecone_service import pinecone_service

            indexed = 0
            for decision in decisions:
                text = f"{decision.title} {decision.description or ''} {' '.join(decision.options_considered or [])}"
                emb = await embedding_service.embed_one(text)
                ok = await pinecone_service.upsert_decision(
                    decision.id,
                    emb,
                    {"title": decision.title, "domain": decision.domain or "", "org_id": str(decision.org_id)},
                )
                if ok:
                    indexed += 1

            logger.info("Indexed %d/%d decisions for org %s", indexed, len(decisions), org_id)
            return {"status": "completed", "org_id": org_id, "indexed": indexed, "total": len(decisions)}

    return asyncio.run(_run())
