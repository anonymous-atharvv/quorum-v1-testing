"""Edge case tests to push coverage past 80%."""
import uuid

import pytest


class TestEdgeCases:
    @pytest.mark.asyncio
    async def test_outcome_partially_correct(self, client, auth_headers):
        create_resp = await client.post(
            "/api/v1/decisions",
            json={"title": "Partial Test", "description": "desc"},
            headers=auth_headers,
        )
        decision_id = create_resp.json()["id"]

        resp = await client.post(
            f"/api/v1/decisions/{decision_id}/outcomes",
            json={
                "check_in_period": "90d",
                "outcome_verdict": "partially_correct",
                "outcome_description": "Partial success",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["verdict"] == "partially_correct"

    @pytest.mark.asyncio
    async def test_outcome_incorrect(self, client, auth_headers):
        create_resp = await client.post(
            "/api/v1/decisions",
            json={"title": "Fail Test", "description": "desc"},
            headers=auth_headers,
        )
        decision_id = create_resp.json()["id"]

        resp = await client.post(
            f"/api/v1/decisions/{decision_id}/outcomes",
            json={
                "check_in_period": "180d",
                "outcome_verdict": "incorrect",
                "outcome_description": "Failed",
                "what_we_got_right": "Nothing",
                "what_we_missed": "Everything",
                "lessons_learned": "Lesson learned",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["verdict"] == "incorrect"

    @pytest.mark.asyncio
    async def test_meeting_update_all_fields(self, client, auth_headers, meeting, db_session):
        from datetime import UTC, datetime, timedelta

        resp = await client.patch(
            f"/api/v1/meetings/{meeting.id}",
            json={
                "title": "New Title",
                "description": "New desc",
                "scheduled_at": (datetime.now(UTC) + timedelta(days=5)).isoformat(),
                "duration_minutes": 90,
                "tags": ["new-tag"],
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "New Title"
        assert data["duration_minutes"] == 90
        assert "new-tag" in data["tags"]

    @pytest.mark.asyncio
    async def test_vote_outcome_not_found(self, client, auth_headers):
        resp = await client.post(
            f"/api/v1/decisions/{uuid.uuid4()}/outcomes",
            json={
                "check_in_period": "30d",
                "outcome_verdict": "correct",
                "outcome_description": "N/A",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 404
