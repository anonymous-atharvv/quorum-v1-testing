#!/usr/bin/env python3
"""Seed the database with demo data for development/testing."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

from app.core.database import async_session_factory, engine
from app.core.security import anonymize_respondent
from app.models.models import (
    Base,
    Decision,
    DecisionOutcome,
    GroupIntelligenceProfile,
    Meeting,
    MeetingParticipant,
    MeetingStatus,
    Organization,
    SurveyResponse,
    User,
    UserRole,
)


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as db:
        org_id = uuid.uuid4()
        org = Organization(
            id=org_id,
            name="Demo Corp",
            domain="demo.com",
            plan="growth",
        )
        db.add(org)

        users = []
        for i, (email, role) in enumerate(
            [
                ("admin@demo.com", UserRole.ADMIN),
                ("facilitator@demo.com", UserRole.FACILITATOR),
                ("alice@demo.com", UserRole.MEMBER),
                ("bob@demo.com", UserRole.MEMBER),
                ("carol@demo.com", UserRole.MEMBER),
            ]
        ):
            user = User(
                id=uuid.uuid4(),
                org_id=org_id,
                auth0_id=f"seed|{email}",
                email=email,
                display_name=email.split("@")[0].capitalize(),
                role=role,
            )
            db.add(user)
            users.append(user)

        await db.flush()

        meeting_id = uuid.uuid4()
        meeting = Meeting(
            id=meeting_id,
            org_id=org_id,
            created_by=users[0].id,
            title="Q1 Strategy Review",
            description="Review Q1 progress and align on Q2 priorities",
            scheduled_at=datetime.now(UTC) + timedelta(hours=2),
            duration_minutes=60,
            status=MeetingStatus.SURVEY_OPEN,
            survey_participant_count=4,
            survey_response_count=3,
            generated_questions=[
                {
                    "id": "q1",
                    "text": "How confident are you in the Q2 roadmap?",
                    "type": "scale_1_10",
                    "include_confidence_rating": True,
                },
                {
                    "id": "q2",
                    "text": "What concerns you about the timeline?",
                    "type": "open_text",
                    "include_confidence_rating": False,
                },
            ],
        )
        db.add(meeting)

        for user in users:
            participant = MeetingParticipant(
                meeting_id=meeting_id,
                user_id=user.id,
                survey_token=f"token_{user.id.hex[:8]}",
            )
            db.add(participant)

        for i, user in enumerate(users[:3]):
            respondent_hash = anonymize_respondent(str(user.id), str(meeting_id))
            db.add(
                SurveyResponse(
                    meeting_id=meeting_id,
                    respondent_hash=respondent_hash,
                    responses=[
                        {"question_id": "q1", "answer": 7 + i, "confidence": 8},
                        {
                            "question_id": "q2",
                            "answer": "Timeline feels tight for the mobile deliverable.",
                        },
                    ],
                )
            )

        decision_id = uuid.uuid4()
        decision = Decision(
            id=decision_id,
            org_id=org_id,
            meeting_id=meeting_id,
            created_by=users[0].id,
            title="Adopt microservices architecture",
            description="Migrate from monolithic to microservices over two quarters",
            domain="engineering",
            key_assumptions=[
                {"assumption": "Team can ramp up on new tech within 4 weeks", "confidence": 0.7},
            ],
            team_confidence=0.75,
        )
        db.add(decision)

        outcome = DecisionOutcome(
            decision_id=decision_id,
            recorded_by=users[0].id,
            check_in_period="30d",
            outcome_verdict="partially_correct",
            outcome_description="Migration started but behind schedule",
            prediction_accuracy_score=0.5,
        )
        db.add(outcome)

        profile = GroupIntelligenceProfile(
            org_id=org_id,
            total_decisions_tracked=10,
            decisions_with_outcomes=5,
            overall_accuracy_score=65.0,
            domain_accuracy={"engineering": 70.0, "product": 60.0},
            identified_patterns=[
                {
                    "pattern_id": "p1",
                    "name": "Timeline Optimism",
                    "description": "Engineering consistently underestimates delivery timelines by ~30%",
                    "confidence": "high",
                }
            ],
        )
        db.add(profile)

        await db.commit()
        print("Database seeded successfully!")


asyncio.run(seed())
