import uuid

import pytest


class TestSurveyAPI:
    @pytest.mark.asyncio
    async def test_generate_survey(self, client, auth_headers, meeting, db_session):
        meeting.status = "draft"
        await db_session.commit()

        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/survey/generate",
            headers=auth_headers,
        )
        assert response.status_code == 202

    @pytest.mark.asyncio
    async def test_generate_survey_not_found(self, client, auth_headers):
        response = await client.post(
            f"/api/v1/meetings/{uuid.uuid4()}/survey/generate",
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_submit_response_anonymous(self, client, meeting, db_session):
        from app.models.models import MeetingParticipant

        token = f"token_{uuid.uuid4().hex[:12]}"

        org = meeting.organization

        test_user = await db_session.get(type(org), org.id) if False else None
        participant = MeetingParticipant(
            id=uuid.uuid4(),
            meeting_id=meeting.id,
            user_id=uuid.uuid4(),
            survey_token=token,
        )
        db_session.add(participant)
        await db_session.commit()

        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/survey/respond",
            json={
                "token": token,
                "responses": [
                    {"question_id": "q1", "answer": 8, "confidence": 7},
                ],
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["submitted"] is True

    @pytest.mark.asyncio
    async def test_submit_response_invalid_token(self, client, meeting):
        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/survey/respond",
            json={
                "token": "nonexistent_token",
                "responses": [],
            },
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_survey_status(self, client, auth_headers, meeting):
        response = await client.get(
            f"/api/v1/meetings/{meeting.id}/survey/status",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "response_rate" in data

    @pytest.mark.asyncio
    async def test_survey_get_with_valid_token(self, client, meeting, db_session):
        from app.models.models import MeetingParticipant

        token = f"survey_get_{uuid.uuid4().hex[:12]}"
        participant = MeetingParticipant(
            id=uuid.uuid4(),
            meeting_id=meeting.id,
            user_id=uuid.uuid4(),
            survey_token=token,
        )
        db_session.add(participant)
        await db_session.commit()

        meeting.generated_questions = [
            {"id": "q1", "text": "Test question?", "type": "open_text"}
        ]
        await db_session.commit()

        response = await client.get(
            f"/api/v1/meetings/{meeting.id}/survey?token={token}",
        )
        assert response.status_code == 200
        data = response.json()
        assert data["meeting_title"] == meeting.title
        assert len(data["questions"]) == 1

    async def test_survey_requires_token_not_jwt(self, client, auth_headers, meeting):
        response = await client.get(
            f"/api/v1/meetings/{meeting.id}/survey?token=invalid_token",
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_survey_status_unauthorized(self, client, meeting):
        response = await client.get(f"/api/v1/meetings/{meeting.id}/survey/status")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_generate_survey_unauthorized(self, client, meeting):
        response = await client.post(f"/api/v1/meetings/{meeting.id}/survey/generate")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_generate_tension_map_insufficient(
        self, client, auth_headers, meeting, db_session
    ):
        from app.models.models import MeetingStatus

        meeting.status = MeetingStatus.SURVEY_OPEN
        meeting.generated_questions = [{"id": "q1", "text": "test?", "type": "open_text"}]
        await db_session.commit()

        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/survey/tension-map",
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_generate_tension_map_not_found(self, client, auth_headers):
        response = await client.post(
            f"/api/v1/meetings/{uuid.uuid4()}/survey/tension-map",
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_generate_tension_map_unauthorized(self, client, meeting):
        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/survey/tension-map",
        )
        assert response.status_code == 403
