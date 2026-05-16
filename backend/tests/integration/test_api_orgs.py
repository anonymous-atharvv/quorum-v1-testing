import pytest


class TestOrgsAPI:
    @pytest.mark.asyncio
    async def test_get_org(self, client, auth_headers):
        response = await client.get("/api/v1/org", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Corp"
        assert data["domain"] == "test.com"
        assert "settings" in data

    @pytest.mark.asyncio
    async def test_get_org_unauthorized(self, client):
        response = await client.get("/api/v1/org")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_org_users(self, client, auth_headers, facilitator, member):
        response = await client.get("/api/v1/org/users", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        emails = [u["email"] for u in data["data"]]
        assert facilitator.email in emails
        assert member.email in emails

    @pytest.mark.asyncio
    async def test_get_org_users_unauthorized(self, client):
        response = await client.get("/api/v1/org/users")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_update_org_name(self, client, org, facilitator):
        from tests.conftest import create_test_jwt

        token = create_test_jwt(
            str(facilitator.id),
            str(facilitator.org_id),
            facilitator.email,
            "admin",
        )
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.patch(
            "/api/v1/org",
            json={
                "name": "Updated Corp",
            },
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["updated"] is True

        get_resp = await client.get("/api/v1/org", headers=headers)
        assert get_resp.json()["name"] == "Updated Corp"

    @pytest.mark.asyncio
    async def test_update_org_settings(self, client, org, facilitator):
        from tests.conftest import create_test_jwt

        token = create_test_jwt(
            str(facilitator.id),
            str(facilitator.org_id),
            facilitator.email,
            "admin",
        )
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.patch(
            "/api/v1/org",
            json={
                "settings": {"ai_context": "new context"},
            },
            headers=headers,
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.asyncio
    async def test_update_org_both_name_and_settings(self, client, org, facilitator):
        from tests.conftest import create_test_jwt

        token = create_test_jwt(
            str(facilitator.id),
            str(facilitator.org_id),
            facilitator.email,
            "admin",
        )
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.patch(
            "/api/v1/org",
            json={
                "name": "Dual Update Corp",
                "settings": {"ai_context": "dual context", "min_survey_response_rate": 0.6},
            },
            headers=headers,
        )
        assert response.status_code == 200

        get_resp = await client.get("/api/v1/org", headers=headers)
        assert get_resp.json()["name"] == "Dual Update Corp"

    async def test_update_org_non_admin_forbidden(self, client, member):
        from tests.conftest import create_test_jwt

        token = create_test_jwt(
            str(member.id),
            str(member.org_id),
            member.email,
            "member",
        )
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.patch(
            "/api/v1/org",
            json={
                "name": "Hacker Attack",
            },
            headers=headers,
        )
        assert response.status_code == 403
