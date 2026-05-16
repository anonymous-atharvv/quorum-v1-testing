import pytest


class TestGDPRAPI:
    @pytest.mark.asyncio
    async def test_export_org_data(self, client, auth_headers, org, meeting):
        response = await client.get("/api/v1/gdpr/export", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["org_id"] == str(org.id)
        assert data["organization"]["name"] == "Test Corp"
        assert len(data["meetings"]) >= 1

    @pytest.mark.asyncio
    async def test_export_org_data_unauthorized(self, client):
        response = await client.get("/api/v1/gdpr/export")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_erase_org_data(self, client, org, facilitator):
        from tests.conftest import create_test_jwt

        token = create_test_jwt(
            str(facilitator.id),
            str(facilitator.org_id),
            facilitator.email,
            "admin",
        )
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.delete("/api/v1/gdpr/erase", headers=headers)
        assert response.status_code == 204

        get_resp = await client.get("/api/v1/org", headers=headers)
        assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_erase_org_data_non_admin_forbidden(self, client, member):
        from tests.conftest import create_test_jwt

        token = create_test_jwt(
            str(member.id),
            str(member.org_id),
            member.email,
            "member",
        )
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.delete("/api/v1/gdpr/erase", headers=headers)
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_erase_org_data_unauthorized(self, client):
        response = await client.delete("/api/v1/gdpr/erase")
        assert response.status_code == 403
