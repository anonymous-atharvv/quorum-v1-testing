import pytest


class TestWebSocketSession:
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
        import uuid

        response = await client.post(
            f"/api/v1/meetings/{uuid.uuid4()}/session/start",
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_end_session(self, client, auth_headers, meeting, db_session):
        from app.models.models import MeetingStatus

        meeting.status = MeetingStatus.DRAFT
        await db_session.commit()

        start_resp = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/start",
            headers=auth_headers,
        )
        assert start_resp.status_code == 201

        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/end",
            headers=auth_headers,
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_start_session_wrong_status(self, client, auth_headers, meeting, db_session):
        from app.models.models import MeetingStatus

        meeting.status = MeetingStatus.LIVE
        await db_session.commit()

        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/start",
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_session_requires_auth(self, client, meeting):
        response = await client.post(
            f"/api/v1/meetings/{meeting.id}/session/start",
        )
        assert response.status_code == 403
