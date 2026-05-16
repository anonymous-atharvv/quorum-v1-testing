import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import utc_now
from app.models.models import (
    Decision,
    DecisionType,
    GroupIntelligenceProfile,
    Meeting,
    MeetingParticipant,
    Organization,
    PostMortemStatus,
    SurveyResponse,
    User,
    UserRole,
)
from app.services.decision_service import decision_service
from app.services.intelligence_service import intelligence_service
from app.services.org_service import org_service
from app.services.outcome_service import outcome_service
from app.services.pattern_service import pattern_service
from app.services.survey_service import survey_service
from app.services.tension_map_service import tension_map_service
from app.services.user_service import user_service


class TestDecisionService:
    async def test_create_decision(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="Test",
            description="Desc",
            domain="eng",
            decision_type="strategy",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.8,
            db=db_session,
        )
        assert d.id is not None
        assert d.title == "Test"
        assert d.decision_type == DecisionType.STRATEGY
        assert d.team_confidence == 0.8
        assert d.check_in_30d_at is not None

    async def test_create_decision_fallback_type(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="T",
            description="D",
            domain="eng",
            decision_type="unknown_type",
            options_considered=[],
            key_assumptions=[],
            team_confidence=None,
            db=db_session,
        )
        assert d.decision_type == DecisionType.OTHER

    async def test_get_decision_found(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="Find Me",
            description="D",
            domain="eng",
            decision_type="tactical",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.5,
            db=db_session,
        )
        found = await decision_service.get_decision(d.id, org.id, db_session)
        assert found is not None
        assert found.title == "Find Me"

    async def test_get_decision_not_found(self, db_session: AsyncSession, org: Organization):
        found = await decision_service.get_decision(uuid.uuid4(), org.id, db_session)
        assert found is None

    async def test_list_decisions(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        for i in range(3):
            await decision_service.create_decision(
                org_id=org.id,
                created_by=facilitator.id,
                meeting_id=None,
                title=f"D{i}",
                description="D",
                domain="eng",
                decision_type="tactical",
                options_considered=[],
                key_assumptions=[],
                team_confidence=0.5,
                db=db_session,
            )
        all_d = await decision_service.list_decisions(org.id, db_session)
        assert len(all_d) == 3

    async def test_list_decisions_empty(self, db_session: AsyncSession, org: Organization):
        all_d = await decision_service.list_decisions(org.id, db_session)
        assert all_d == []

    async def test_submit_post_mortem(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="PM",
            description="D",
            domain="eng",
            decision_type="tactical",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.5,
            db=db_session,
        )
        result = await decision_service.submit_post_mortem(
            d.id, org.id, "Great notes", "completed", db_session
        )
        assert result is not None
        assert result.post_mortem_status == PostMortemStatus.COMPLETED
        assert result.post_mortem_notes == "Great notes"
        assert result.post_mortem_completed_at is not None

    async def test_submit_post_mortem_skipped(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="PM",
            description="D",
            domain="eng",
            decision_type="tactical",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.5,
            db=db_session,
        )
        result = await decision_service.submit_post_mortem(d.id, org.id, "", "skipped", db_session)
        assert result.post_mortem_status == PostMortemStatus.SKIPPED

    async def test_submit_post_mortem_not_found(self, db_session: AsyncSession, org: Organization):
        result = await decision_service.submit_post_mortem(
            uuid.uuid4(), org.id, "N", "completed", db_session
        )
        assert result is None


class TestOutcomeService:
    async def test_record_outcome(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="OC",
            description="D",
            domain="eng",
            decision_type="tactical",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.5,
            db=db_session,
        )
        o = await outcome_service.record_outcome(
            decision_id=d.id,
            recorded_by=facilitator.id,
            check_in_period="30d",
            outcome_verdict="correct",
            outcome_description="It worked",
            what_we_got_right="Right",
            what_we_missed=None,
            key_assumptions_that_failed=[],
            prediction_accuracy_score=1.0,
            lessons_learned=None,
            db=db_session,
        )
        assert o.id is not None
        assert o.outcome_verdict == "correct"
        assert o.prediction_accuracy_score == 1.0
        assert o.check_in_period == "30d"

    async def test_record_outcome_marks_decision(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="OC",
            description="D",
            domain="eng",
            decision_type="tactical",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.5,
            db=db_session,
        )
        await outcome_service.record_outcome(
            decision_id=d.id,
            recorded_by=facilitator.id,
            check_in_period="90d",
            outcome_verdict="partially_correct",
            outcome_description="Mixed",
            what_we_got_right=None,
            what_we_missed="A lot",
            key_assumptions_that_failed=["assumption1"],
            prediction_accuracy_score=0.5,
            lessons_learned="Learn",
            db=db_session,
        )
        from sqlalchemy import select

        result = await db_session.execute(select(Decision).where(Decision.id == d.id))
        refreshed = result.scalar_one()
        assert refreshed.check_in_90d_sent is True
        assert refreshed.check_in_30d_sent is False

    async def test_list_outcomes(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="OC",
            description="D",
            domain="eng",
            decision_type="tactical",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.5,
            db=db_session,
        )
        for period in ["30d", "90d", "180d"]:
            await outcome_service.record_outcome(
                decision_id=d.id,
                recorded_by=facilitator.id,
                check_in_period=period,
                outcome_verdict="correct",
                outcome_description="Ok",
                what_we_got_right=None,
                what_we_missed=None,
                key_assumptions_that_failed=[],
                prediction_accuracy_score=1.0,
                lessons_learned=None,
                db=db_session,
            )
        outcomes = await outcome_service.list_outcomes(d.id, db_session)
        assert len(outcomes) == 3

    async def test_list_outcomes_empty(self, db_session: AsyncSession):
        outcomes = await outcome_service.list_outcomes(uuid.uuid4(), db_session)
        assert outcomes == []


class TestSurveyService:
    async def test_send_survey_invitations(
        self, db_session: AsyncSession, org: Organization, meeting: Meeting, facilitator: User
    ):
        u2 = User(
            id=uuid.uuid4(),
            org_id=org.id,
            auth0_id="auth0|inv2",
            email="inv2@t.com",
            role=UserRole.MEMBER,
        )
        db_session.add(u2)
        await db_session.commit()
        p1 = MeetingParticipant(id=uuid.uuid4(), meeting_id=meeting.id, user_id=facilitator.id)
        p2 = MeetingParticipant(id=uuid.uuid4(), meeting_id=meeting.id, user_id=u2.id)
        db_session.add_all([p1, p2])
        await db_session.commit()

        count = await survey_service.send_survey_invitations(meeting.id, db_session)
        assert count == 2

    async def test_send_survey_invitations_already_sent(
        self, db_session: AsyncSession, meeting: Meeting, facilitator: User
    ):
        p = MeetingParticipant(
            id=uuid.uuid4(),
            meeting_id=meeting.id,
            user_id=facilitator.id,
            survey_token="existing",
            survey_sent_at=utc_now(),
        )
        db_session.add(p)
        await db_session.commit()

        count = await survey_service.send_survey_invitations(meeting.id, db_session)
        assert count == 0

    async def test_submit_response_new(
        self, db_session: AsyncSession, org: Organization, meeting: Meeting, facilitator: User
    ):
        from app.core.security import generate_survey_token

        token = generate_survey_token()
        p = MeetingParticipant(
            id=uuid.uuid4(), meeting_id=meeting.id, user_id=facilitator.id, survey_token=token
        )
        db_session.add(p)
        meeting.survey_participant_count = 1
        await db_session.commit()

        result = await survey_service.submit_response(
            meeting.id, token, [{"question_id": "q1", "answer": 5}], db_session
        )
        assert result is not None
        assert len(result.responses) == 1
        from sqlalchemy import select

        refreshed = (
            await db_session.execute(select(Meeting).where(Meeting.id == meeting.id))
        ).scalar_one()
        assert refreshed.survey_response_count == 1

    async def test_submit_response_updates_existing(
        self, db_session: AsyncSession, org: Organization, meeting: Meeting, facilitator: User
    ):
        from app.core.security import generate_survey_token

        token = generate_survey_token()
        p = MeetingParticipant(
            id=uuid.uuid4(), meeting_id=meeting.id, user_id=facilitator.id, survey_token=token
        )
        db_session.add(p)
        meeting.survey_participant_count = 1
        meeting.survey_response_count = 1
        await db_session.commit()

        from app.core.security import anonymize_respondent

        h = anonymize_respondent(str(facilitator.id), str(meeting.id))
        existing = SurveyResponse(
            id=uuid.uuid4(),
            meeting_id=meeting.id,
            respondent_hash=h,
            responses=[{"question_id": "q1", "answer": 3}],
        )
        db_session.add(existing)
        await db_session.commit()

        result = await survey_service.submit_response(
            meeting.id, token, [{"question_id": "q1", "answer": 8}], db_session
        )
        assert result.responses[0]["answer"] == 8
        from sqlalchemy import select

        refreshed = (
            await db_session.execute(select(Meeting).where(Meeting.id == meeting.id))
        ).scalar_one()
        assert refreshed.survey_response_count == 1

    async def test_submit_response_invalid_token(self, db_session: AsyncSession, meeting: Meeting):
        result = await survey_service.submit_response(meeting.id, "bad_token", [], db_session)
        assert result is None

    async def test_get_response_rate(self, db_session: AsyncSession, meeting: Meeting):
        meeting.survey_participant_count = 10
        meeting.survey_response_count = 4
        await db_session.commit()
        rate = await survey_service.get_response_rate(meeting.id, db_session)
        assert rate == 0.4

    async def test_get_response_rate_no_participants(self, db_session: AsyncSession):
        rate = await survey_service.get_response_rate(uuid.uuid4(), db_session)
        assert rate == 0.0

    async def test_get_participant_by_token(
        self, db_session: AsyncSession, meeting: Meeting, facilitator: User
    ):
        from app.core.security import generate_survey_token

        token = generate_survey_token()
        p = MeetingParticipant(
            id=uuid.uuid4(), meeting_id=meeting.id, user_id=facilitator.id, survey_token=token
        )
        db_session.add(p)
        await db_session.commit()

        found = await survey_service.get_participant_by_token(token, db_session)
        assert found is not None
        assert found.survey_token == token

    async def test_get_participant_by_token_not_found(self, db_session: AsyncSession):
        found = await survey_service.get_participant_by_token("nope", db_session)
        assert found is None


class TestTensionMapService:
    async def test_generate_insufficient_responses(
        self, db_session: AsyncSession, meeting: Meeting
    ):
        meeting.survey_participant_count = 10
        meeting.survey_response_count = 1
        await db_session.commit()
        output, status = await tension_map_service.generate(meeting.id, db_session)
        assert output is None
        assert status == "insufficient_responses"

    async def test_generate_no_responses(self, db_session: AsyncSession, meeting: Meeting):
        meeting.survey_participant_count = 10
        meeting.survey_response_count = 5
        await db_session.commit()
        output, status = await tension_map_service.generate(meeting.id, db_session)
        assert output is None
        assert status == "no_responses"

    async def test_generate_success(self, db_session: AsyncSession, meeting: Meeting):
        from app.core.security import anonymize_respondent

        h = anonymize_respondent("user1", str(meeting.id))
        sr = SurveyResponse(
            id=uuid.uuid4(), meeting_id=meeting.id, respondent_hash=h, responses=[{"q": "a"}]
        )
        db_session.add(sr)
        meeting.survey_participant_count = 2
        meeting.survey_response_count = 1
        await db_session.commit()

        output, status = await tension_map_service.generate(meeting.id, db_session)
        assert output is not None
        assert len(output.consensus_areas) > 0
        assert len(output.tension_areas) > 0

    async def test_generate_low_confidence(self, db_session: AsyncSession, meeting: Meeting):
        from app.core.security import anonymize_respondent

        h = anonymize_respondent("user1", str(meeting.id))
        sr = SurveyResponse(
            id=uuid.uuid4(), meeting_id=meeting.id, respondent_hash=h, responses=[{"q": "a"}]
        )
        db_session.add(sr)
        meeting.survey_participant_count = 5
        meeting.survey_response_count = 2
        await db_session.commit()

        output, status = await tension_map_service.generate(meeting.id, db_session)
        assert output is not None
        assert status == "low_confidence"
        assert output.confidence < 0.5

    async def test_generate_meeting_not_found(self, db_session: AsyncSession):
        output, status = await tension_map_service.generate(uuid.uuid4(), db_session)
        assert output is None
        assert status == "meeting_not_found"

    async def test_get_tension_map(self, db_session: AsyncSession, meeting: Meeting):
        meeting.tension_map = {"key": "value"}
        await db_session.commit()
        result = await tension_map_service.get_tension_map(meeting.id, db_session)
        assert result == {"key": "value"}

    async def test_get_tension_map_not_found(self, db_session: AsyncSession):
        result = await tension_map_service.get_tension_map(uuid.uuid4(), db_session)
        assert result is None


class TestPatternService:
    async def test_get_or_create_profile_creates(self, db_session: AsyncSession, org: Organization):
        profile = await pattern_service.get_or_create_profile(org.id, db_session)
        assert profile is not None
        assert profile.org_id == org.id

    async def test_get_or_create_profile_returns_existing(
        self, db_session: AsyncSession, org: Organization
    ):
        p1 = await pattern_service.get_or_create_profile(org.id, db_session)
        p2 = await pattern_service.get_or_create_profile(org.id, db_session)
        assert p1.id == p2.id

    async def test_refresh_profile_empty(self, db_session: AsyncSession, org: Organization):
        profile = await pattern_service.refresh_profile(org.id, db_session)
        assert profile.total_decisions_tracked == 0
        assert profile.decisions_with_outcomes == 0
        assert profile.overall_accuracy_score is None
        assert profile.domain_accuracy == {}

    async def test_refresh_profile_with_data(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="R",
            description="D",
            domain="eng",
            decision_type="tactical",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.5,
            db=db_session,
        )
        await outcome_service.record_outcome(
            decision_id=d.id,
            recorded_by=facilitator.id,
            check_in_period="30d",
            outcome_verdict="correct",
            outcome_description="Ok",
            what_we_got_right=None,
            what_we_missed=None,
            key_assumptions_that_failed=[],
            prediction_accuracy_score=1.0,
            lessons_learned=None,
            db=db_session,
        )
        profile = await pattern_service.refresh_profile(org.id, db_session)
        assert profile.total_decisions_tracked == 1
        assert profile.decisions_with_outcomes == 1
        assert profile.overall_accuracy_score is not None
        assert profile.overall_accuracy_score == 100.0
        assert "eng" in profile.domain_accuracy


class TestIntelligenceService:
    async def test_get_profile_none(self, db_session: AsyncSession, org: Organization):
        profile = await intelligence_service.get_profile(org.id, db_session)
        assert profile is None

    async def test_get_profile_found(self, db_session: AsyncSession, org: Organization):
        p = GroupIntelligenceProfile(org_id=org.id)
        db_session.add(p)
        await db_session.commit()
        profile = await intelligence_service.get_profile(org.id, db_session)
        assert profile is not None
        assert profile.org_id == org.id

    async def test_refresh_profile_creates(self, db_session: AsyncSession, org: Organization):
        profile = await intelligence_service.refresh_profile(org.id, db_session)
        assert profile is not None
        assert profile.total_decisions_tracked == 0

    async def test_refresh_profile_updates_existing(
        self, db_session: AsyncSession, org: Organization
    ):
        p = GroupIntelligenceProfile(org_id=org.id)
        db_session.add(p)
        await db_session.commit()

        profile = await intelligence_service.refresh_profile(org.id, db_session)
        assert profile.id == p.id

    async def test_get_patterns_empty(self, db_session: AsyncSession, org: Organization):
        patterns = await intelligence_service.get_patterns(org.id, db_session)
        assert patterns == []

    async def test_get_patterns_with_data(self, db_session: AsyncSession, org: Organization):
        p = GroupIntelligenceProfile(org_id=org.id, identified_patterns=[{"type": "hippo"}])
        db_session.add(p)
        await db_session.commit()
        patterns = await intelligence_service.get_patterns(org.id, db_session)
        assert len(patterns) == 1
        assert patterns[0]["type"] == "hippo"

    async def test_get_calibration_empty(self, db_session: AsyncSession, org: Organization):
        calibration = await intelligence_service.get_calibration(org.id, db_session)
        assert calibration["calibration_curve"] == []
        assert calibration["overconfidence_index"] == 0.0

    async def test_get_calibration_with_data(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="C",
            description="D",
            domain="eng",
            decision_type="tactical",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.8,
            db=db_session,
        )
        await outcome_service.record_outcome(
            decision_id=d.id,
            recorded_by=facilitator.id,
            check_in_period="30d",
            outcome_verdict="correct",
            outcome_description="Ok",
            what_we_got_right=None,
            what_we_missed=None,
            key_assumptions_that_failed=[],
            prediction_accuracy_score=1.0,
            lessons_learned=None,
            db=db_session,
        )
        calibration = await intelligence_service.get_calibration(org.id, db_session)
        assert len(calibration["calibration_curve"]) > 0
        assert isinstance(calibration["overconfidence_index"], float)

    async def test_get_domain_intelligence_empty(self, db_session: AsyncSession, org: Organization):
        result = await intelligence_service.get_domain_intelligence(org.id, "eng", db_session)
        assert result["domain"] == "eng"
        assert result["decision_count"] == 0
        assert result["average_accuracy"] is None

    async def test_get_domain_intelligence_with_data(
        self, db_session: AsyncSession, org: Organization, facilitator: User
    ):
        d = await decision_service.create_decision(
            org_id=org.id,
            created_by=facilitator.id,
            meeting_id=None,
            title="DI",
            description="D",
            domain="eng",
            decision_type="tactical",
            options_considered=[],
            key_assumptions=[],
            team_confidence=0.5,
            db=db_session,
        )
        await outcome_service.record_outcome(
            decision_id=d.id,
            recorded_by=facilitator.id,
            check_in_period="30d",
            outcome_verdict="correct",
            outcome_description="Ok",
            what_we_got_right=None,
            what_we_missed=None,
            key_assumptions_that_failed=[],
            prediction_accuracy_score=1.0,
            lessons_learned=None,
            db=db_session,
        )
        result = await intelligence_service.get_domain_intelligence(org.id, "eng", db_session)
        assert result["decision_count"] == 1
        assert result["average_accuracy"] == 100.0


class TestUserService:
    async def test_get_by_auth0_id(self, db_session: AsyncSession, org: Organization):
        u = User(
            id=uuid.uuid4(),
            org_id=org.id,
            auth0_id="auth0|test",
            email="t@t.com",
            role=UserRole.MEMBER,
        )
        db_session.add(u)
        await db_session.commit()

        found = await user_service.get_by_auth0_id("auth0|test", db_session)
        assert found is not None
        assert found.email == "t@t.com"

    async def test_get_by_auth0_id_not_found(self, db_session: AsyncSession):
        found = await user_service.get_by_auth0_id("nope", db_session)
        assert found is None

    async def test_get_by_id(self, db_session: AsyncSession, org: Organization):
        u = User(
            id=uuid.uuid4(),
            org_id=org.id,
            auth0_id="auth0|tid",
            email="tid@t.com",
            role=UserRole.MEMBER,
        )
        db_session.add(u)
        await db_session.commit()

        found = await user_service.get_by_id(u.id, db_session)
        assert found is not None

    async def test_create_user(self, db_session: AsyncSession, org: Organization):
        u = await user_service.create_user(
            org.id, "auth0|new", "new@t.com", "New User", UserRole.ADMIN, db_session
        )
        assert u.id is not None
        assert u.auth0_id == "auth0|new"
        assert u.display_name == "New User"
        assert u.role == UserRole.ADMIN

    async def test_list_org_users(self, db_session: AsyncSession, org: Organization):
        for i in range(3):
            db_session.add(
                User(
                    id=uuid.uuid4(),
                    org_id=org.id,
                    auth0_id=f"auth0|u{i}",
                    email=f"u{i}@t.com",
                    role=UserRole.MEMBER,
                )
            )
        await db_session.commit()

        users = await user_service.list_org_users(org.id, db_session)
        assert len(users) == 3

    async def test_remove_user(self, db_session: AsyncSession, org: Organization):
        u = User(
            id=uuid.uuid4(),
            org_id=org.id,
            auth0_id="auth0|del",
            email="del@t.com",
            role=UserRole.MEMBER,
        )
        db_session.add(u)
        await db_session.commit()

        removed = await user_service.remove_user(u.id, org.id, db_session)
        assert removed is True
        found = await user_service.get_by_id(u.id, db_session)
        assert found is None

    async def test_remove_user_not_found(self, db_session: AsyncSession, org: Organization):
        removed = await user_service.remove_user(uuid.uuid4(), org.id, db_session)
        assert removed is False

    async def test_update_profile(self, db_session: AsyncSession, org: Organization):
        u = User(
            id=uuid.uuid4(),
            org_id=org.id,
            auth0_id="auth0|up",
            email="up@t.com",
            role=UserRole.MEMBER,
        )
        db_session.add(u)
        await db_session.commit()

        updated = await user_service.update_profile(u.id, "Updated Name", db_session)
        assert updated.display_name == "Updated Name"

    async def test_get_or_create_for_auth0_new(self, db_session: AsyncSession):
        u = await user_service.get_or_create_for_auth0(
            db_session, "auth0|fresh", "fresh@newco.com", "Fresh"
        )
        assert u is not None
        assert u.auth0_id == "auth0|fresh"

    async def test_get_or_create_for_auth0_existing(
        self, db_session: AsyncSession, org: Organization
    ):
        u1 = await user_service.get_or_create_for_auth0(
            db_session, "auth0|existing", "exist@t.com", "Existing"
        )
        uid = u1.id
        u2 = await user_service.get_or_create_for_auth0(
            db_session, "auth0|existing", "exist@t.com", "Existing"
        )
        assert u2.id == uid

    async def test_get_by_email(self, db_session: AsyncSession, org: Organization):
        u = User(
            id=uuid.uuid4(),
            org_id=org.id,
            auth0_id="auth0|em",
            email="em@t.com",
            role=UserRole.MEMBER,
        )
        db_session.add(u)
        await db_session.commit()

        found = await user_service.get_by_email("em@t.com", org.id, db_session)
        assert found is not None
        assert found.email == "em@t.com"

    async def test_get_by_email_cross_org(self, db_session: AsyncSession):
        o1 = Organization(id=uuid.uuid4(), name="O1", domain="o1.com")
        o2 = Organization(id=uuid.uuid4(), name="O2", domain="o2.com")
        db_session.add_all([o1, o2])
        await db_session.commit()
        u = User(
            id=uuid.uuid4(),
            org_id=o1.id,
            auth0_id="auth0|em2",
            email="em2@t.com",
            role=UserRole.MEMBER,
        )
        db_session.add(u)
        await db_session.commit()

        found = await user_service.get_by_email("em2@t.com", o2.id, db_session)
        assert found is None


class TestOrgService:
    async def test_get_by_id(self, db_session: AsyncSession, org: Organization):
        found = await org_service.get_by_id(org.id, db_session)
        assert found is not None
        assert found.name == "Test Corp"

    async def test_get_by_id_not_found(self, db_session: AsyncSession):
        found = await org_service.get_by_id(uuid.uuid4(), db_session)
        assert found is None

    async def test_create_org(self, db_session: AsyncSession):
        o = await org_service.create("New Org", "new.org", "growth", db_session)
        assert o.id is not None
        assert o.name == "New Org"
        assert o.plan == "growth"

    async def test_update_settings(self, db_session: AsyncSession, org: Organization):
        updated = await org_service.update_settings(org.id, {"theme": "dark"}, db_session)
        assert updated.settings == {"theme": "dark"}

    async def test_update_settings_merges(self, db_session: AsyncSession, org: Organization):
        org.settings = {"existing": "val"}
        await db_session.commit()

        updated = await org_service.update_settings(org.id, {"new": "value"}, db_session)
        assert updated.settings == {"existing": "val", "new": "value"}

    async def test_update_settings_not_found(self, db_session: AsyncSession):
        result = await org_service.update_settings(uuid.uuid4(), {}, db_session)
        assert result is None

    async def test_get_seats_used(self, db_session: AsyncSession, org: Organization):
        seats = await org_service.get_seats_used(org.id, db_session)
        assert seats is not None

    async def test_get_intelligence_profile_empty(
        self, db_session: AsyncSession, org: Organization
    ):
        profile = await org_service.get_intelligence_profile(org.id, db_session)
        assert profile["total_decisions_tracked"] == 0
        assert profile["identified_patterns"] == []

    async def test_get_intelligence_profile_with_data(
        self, db_session: AsyncSession, org: Organization
    ):
        p = GroupIntelligenceProfile(org_id=org.id, total_decisions_tracked=5)
        db_session.add(p)
        await db_session.commit()

        profile = await org_service.get_intelligence_profile(org.id, db_session)
        assert profile["total_decisions_tracked"] == 5
