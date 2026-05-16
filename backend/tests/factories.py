import uuid
from datetime import UTC, datetime, timedelta

from app.models.models import (
    Decision,
    DecisionOutcome,
    Meeting,
    MeetingParticipant,
    MeetingStatus,
    Organization,
    SurveyResponse,
    User,
    UserRole,
)


def make_org(**kwargs) -> Organization:
    defaults = dict(
        id=uuid.uuid4(),
        name="Test Org",
        domain="test.org",
        plan="starter",
    )
    defaults.update(kwargs)
    return Organization(**defaults)


def make_user(org_id, **kwargs) -> User:
    defaults = dict(
        id=uuid.uuid4(),
        org_id=org_id,
        auth0_id=f"auth0|{uuid.uuid4().hex[:8]}",
        email=f"user{uuid.uuid4().hex[:4]}@test.com",
        display_name="Test User",
        role=UserRole.MEMBER,
    )
    defaults.update(kwargs)
    return User(**defaults)


def make_meeting(org_id, created_by, **kwargs) -> Meeting:
    defaults = dict(
        id=uuid.uuid4(),
        org_id=org_id,
        created_by=created_by,
        title="Test Meeting",
        description="A meeting for testing",
        scheduled_at=datetime.now(UTC) + timedelta(hours=1),
        duration_minutes=60,
        status=MeetingStatus.DRAFT,
    )
    defaults.update(kwargs)
    return Meeting(**defaults)


def make_participant(meeting_id, user_id, **kwargs) -> MeetingParticipant:
    defaults = dict(
        id=uuid.uuid4(),
        meeting_id=meeting_id,
        user_id=user_id,
        survey_token=f"token_{uuid.uuid4().hex[:12]}",
    )
    defaults.update(kwargs)
    return MeetingParticipant(**defaults)


def make_survey_response(meeting_id, respondent_hash, **kwargs) -> SurveyResponse:
    defaults = dict(
        id=uuid.uuid4(),
        meeting_id=meeting_id,
        respondent_hash=respondent_hash,
        responses=[
            {"question_id": "q1", "answer": 8, "confidence": 7},
        ],
    )
    defaults.update(kwargs)
    return SurveyResponse(**defaults)


def make_decision(org_id, created_by, **kwargs) -> Decision:
    defaults = dict(
        id=uuid.uuid4(),
        org_id=org_id,
        created_by=created_by,
        title="Test Decision",
        description="A test decision",
        domain="engineering",
        team_confidence=0.7,
    )
    defaults.update(kwargs)
    return Decision(**defaults)


def make_outcome(decision_id, recorded_by, **kwargs) -> DecisionOutcome:
    defaults = dict(
        id=uuid.uuid4(),
        decision_id=decision_id,
        recorded_by=recorded_by,
        check_in_period="30d",
        outcome_verdict="correct",
        outcome_description="It went well",
        prediction_accuracy_score=1.0,
    )
    defaults.update(kwargs)
    return DecisionOutcome(**defaults)
