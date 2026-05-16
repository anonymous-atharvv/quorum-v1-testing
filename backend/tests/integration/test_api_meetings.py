import uuid
from datetime import UTC, datetime, timedelta

import pytest


class TestMeetingsAPI:
    @pytest.mark.asyncio
    async def test_create_meeting(self, client, auth_headers):
        response = await client.post(
            "/api/v1/meetings",
            json={
                "title": "New Meeting",
                "description": "Desc",
                "scheduled_at": (datetime.now(UTC) + timedelta(hours=2)).isoformat(),
                "duration_minutes": 60,
                "platform": "zoom",
                "tags": ["sprint"],
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "New Meeting"
        assert data["status"] == "draft"

    @pytest.mark.asyncio
    async def test_list_meetings(self, client, auth_headers, meeting):
        response = await client.get("/api/v1/meetings", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert len(data["data"]) >= 1
        assert data["data"][0]["title"] == meeting.title

    @pytest.mark.asyncio
    async def test_list_meetings_filtered(self, client, auth_headers, meeting):
        response = await client.get("/api/v1/meetings?status=upcoming", headers=auth_headers)
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_list_meetings_unauthorized(self, client):
        response = await client.get("/api/v1/meetings")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_meeting(self, client, auth_headers, meeting):
        response = await client.get(f"/api/v1/meetings/{meeting.id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == meeting.title

    @pytest.mark.asyncio
    async def test_get_meeting_not_found(self, client, auth_headers):
        response = await client.get(f"/api/v1/meetings/{uuid.uuid4()}", headers=auth_headers)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_meeting_unauthorized(self, client, meeting):
        response = await client.get(f"/api/v1/meetings/{meeting.id}")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_update_meeting(self, client, auth_headers, meeting):
        response = await client.patch(
            f"/api/v1/meetings/{meeting.id}",
            json={
                "title": "Updated Title",
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"

    @pytest.mark.asyncio
    async def test_update_meeting_not_found(self, client, auth_headers):
        response = await client.patch(
            f"/api/v1/meetings/{uuid.uuid4()}",
            json={
                "title": "Nope",
            },
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_meeting_live_forbidden(self, client, auth_headers, meeting, db_session):
        from app.models.models import MeetingStatus

        meeting.status = MeetingStatus.LIVE
        await db_session.commit()

        response = await client.patch(
            f"/api/v1/meetings/{meeting.id}",
            json={
                "title": "Hack",
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_end_meeting(self, client, auth_headers, meeting):
        response = await client.post(f"/api/v1/meetings/{meeting.id}/end", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ended"

    @pytest.mark.asyncio
    async def test_end_meeting_not_found(self, client, auth_headers):
        response = await client.post(f"/api/v1/meetings/{uuid.uuid4()}/end", headers=auth_headers)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_end_meeting_unauthorized(self, client, meeting):
        response = await client.post(f"/api/v1/meetings/{meeting.id}/end")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_facilitator_brief(self, client, auth_headers, meeting, db_session):
        meeting.facilitator_brief = "Test facilitator brief"
        await db_session.commit()

        response = await client.get(
            f"/api/v1/meetings/{meeting.id}/facilitator-brief", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "brief" in data
        assert data["brief"] == "Test facilitator brief"

    @pytest.mark.asyncio
    async def test_get_facilitator_brief_not_found(self, client, auth_headers):
        response = await client.get(
            f"/api/v1/meetings/{uuid.uuid4()}/facilitator-brief", headers=auth_headers
        )
        assert response.status_code == 404
