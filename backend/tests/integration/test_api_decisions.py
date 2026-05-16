import uuid

import pytest


class TestDecisionsAPI:
    @pytest.mark.asyncio
    async def test_create_decision(self, client, auth_headers):
        response = await client.post(
            "/api/v1/decisions",
            json={
                "title": "Test Decision",
                "description": "Description",
                "domain": "engineering",
                "decision_type": "go_no_go",
                "team_confidence": 0.75,
                "options_considered": [
                    {"option": "Option A", "was_chosen": True, "rationale": "Better fit"},
                ],
                "key_assumptions": [
                    {"assumption": "Market is ready", "confidence": 0.7},
                ],
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Decision"
        assert data["team_confidence"] == 0.75
        assert data["check_in_30d_at"] is not None

    @pytest.mark.asyncio
    async def test_list_decisions(self, client, auth_headers):
        response = await client.get("/api/v1/decisions", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "pagination" in data

    @pytest.mark.asyncio
    async def test_get_decision(self, client, auth_headers):
        create_resp = await client.post(
            "/api/v1/decisions",
            json={
                "title": "Get Test",
                "description": "Desc",
            },
            headers=auth_headers,
        )
        decision_id = create_resp.json()["id"]

        response = await client.get(f"/api/v1/decisions/{decision_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Get Test"

    @pytest.mark.asyncio
    async def test_get_decision_not_found(self, client, auth_headers):
        response = await client.get(f"/api/v1/decisions/{uuid.uuid4()}", headers=auth_headers)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_decision(self, client, auth_headers):
        create_resp = await client.post(
            "/api/v1/decisions",
            json={"title": "Original Title", "description": "Original"},
            headers=auth_headers,
        )
        decision_id = create_resp.json()["id"]

        response = await client.patch(
            f"/api/v1/decisions/{decision_id}",
            json={"title": "Updated Title", "team_confidence": 0.85},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"
        assert data["team_confidence"] == 0.85

    @pytest.mark.asyncio
    async def test_update_decision_not_found(self, client, auth_headers):
        response = await client.patch(
            f"/api/v1/decisions/{uuid.uuid4()}",
            json={"title": "Nope"},
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_submit_post_mortem(self, client, auth_headers):
        create_resp = await client.post(
            "/api/v1/decisions",
            json={
                "title": "Post Mortem Test",
                "description": "Desc",
            },
            headers=auth_headers,
        )
        decision_id = create_resp.json()["id"]

        response = await client.post(
            f"/api/v1/decisions/{decision_id}/post-mortem",
            json={"notes": "Good decision overall", "status": "completed"},
            headers=auth_headers,
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_search_decisions(self, client, auth_headers):
        await client.post(
            "/api/v1/decisions",
            json={"title": "Searchable Decision", "description": "Find me"},
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/decisions?search=Searchable", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        titles = [d["title"] for d in data["data"]]
        assert "Searchable Decision" in titles

    @pytest.mark.asyncio
    async def test_search_decisions_no_results(self, client, auth_headers):
        response = await client.get(
            "/api/v1/decisions?search=zzzzz_nonexistent", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 0

    @pytest.mark.asyncio
    async def test_list_decisions_filtered_by_domain(self, client, auth_headers):
        await client.post(
            "/api/v1/decisions",
            json={"title": "Domain Filter Test", "description": "test", "domain": "product"},
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/decisions?domain=product", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        titles = [d["title"] for d in data["data"]]
        assert "Domain Filter Test" in titles

    @pytest.mark.asyncio
    async def test_decision_audit_log(self, client, auth_headers):
        create_resp = await client.post(
            "/api/v1/decisions",
            json={"title": "Audit Log Test", "description": "test"},
            headers=auth_headers,
        )
        decision_id = create_resp.json()["id"]
        response = await client.get(
            f"/api/v1/decisions/{decision_id}/audit-log", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    async def test_record_outcome(self, client, auth_headers):
        create_resp = await client.post(
            "/api/v1/decisions",
            json={
                "title": "Outcome Test",
                "description": "Desc",
                "key_assumptions": [
                    {"assumption": "Assumption 1", "confidence": 0.8},
                ],
            },
            headers=auth_headers,
        )
        decision_id = create_resp.json()["id"]

        response = await client.post(
            f"/api/v1/decisions/{decision_id}/outcomes",
            json={
                "check_in_period": "30d",
                "outcome_verdict": "correct",
                "outcome_description": "Successful outcome",
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["verdict"] == "correct"
