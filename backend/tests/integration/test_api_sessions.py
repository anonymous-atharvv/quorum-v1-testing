import uuid

import pytest


class TestSessionsAPI:
    @pytest.mark.asyncio
    async def test_get_session_summary(self, client, auth_headers, meeting, db_session):
        from datetime import timedelta

        from app.core.security import utc_now
        from app.models.models import LiveMeetingSession, MeetingStatus

        meeting.status = MeetingStatus.LIVE
        meeting.live_session_started_at = utc_now() - timedelta(minutes=20)
        session = LiveMeetingSession(
            meeting_id=meeting.id,
            started_at=meeting.live_session_started_at,
            speaking_distribution={},
            hippo_events=[],
            total_seconds=1200,
        )
        db_session.add(session)
        await db_session.commit()

        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/end",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["duration_minutes"] == 20
        assert "speaking_distribution" in data
        assert "alerts_delivered" in data

    @pytest.mark.asyncio
    async def test_start_session(self, client, auth_headers, meeting, db_session):
        from app.models.models import MeetingStatus

        meeting.status = MeetingStatus.DRAFT
        await db_session.commit()

        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/start",
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert "session_id" in data
        assert "websocket_url" in data

    @pytest.mark.asyncio
    async def test_start_session_not_found(self, client, auth_headers):
        response = await client.post(
            f"/api/v1/meetings/{uuid.uuid4()}/session/start",
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_start_session_unauthorized(self, client, meeting):
        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/start",
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_start_session_wrong_status(self, client, auth_headers, meeting, db_session):
        from app.models.models import MeetingStatus

        meeting.status = MeetingStatus.ENDED
        await db_session.commit()

        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/start",
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_end_session(self, client, auth_headers, meeting, db_session):
        from app.models.models import MeetingStatus

        meeting.status = MeetingStatus.LIVE
        await db_session.commit()

        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/end",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "duration_minutes" in data

    @pytest.mark.asyncio
    async def test_end_session_not_found(self, client, auth_headers):
        response = await client.post(
            f"/api/v1/meetings/{uuid.uuid4()}/session/end",
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_end_session_unauthorized(self, client, meeting):
        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/end",
        )
        assert response.status_code == 403
