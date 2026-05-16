import pytest


class TestAuthAPI:
    @pytest.mark.asyncio
    async def test_dev_login_creates_user_and_org(self, client):
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "newuser@test.com",
                "password": "test123",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data

    @pytest.mark.asyncio
    async def test_dev_login_reuses_existing_user(self, client):
        r1 = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "existing@test.com",
                "password": "test123",
            },
        )
        assert r1.status_code == 200
        r2 = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "existing@test.com",
                "password": "test123",
            },
        )
        assert r2.status_code == 200

    @pytest.mark.asyncio
    async def test_login_fails_with_bad_email(self, client):
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "",
                "password": "test123",
            },
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_auth_me_returns_profile(self, client, auth_headers):
        response = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "user" in data
        assert "org" in data
        assert data["user"]["email"] == "facilitator@test.com"

    @pytest.mark.asyncio
    async def test_auth_me_fails_without_token(self, client):
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_auth_me_fails_with_bad_token(self, client):
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid_token_here"},
        )
        assert response.status_code in (403, 422)

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"

    @pytest.mark.asyncio
    async def test_api_root(self, client):
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "Quorum API" in data.get("service", "")
