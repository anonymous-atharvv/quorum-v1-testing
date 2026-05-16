import pytest


class TestWebhooksAPI:
    @pytest.mark.asyncio
    async def test_stripe_webhook_unverified(self, client):
        response = await client.post(
            "/api/v1/webhooks/stripe",
            json={"type": "invoice.paid"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["acknowledged"] is True
        assert data["event_type"] == "unverified"

    @pytest.mark.asyncio
    async def test_stripe_webhook_no_body(self, client):
        response = await client.post(
            "/api/v1/webhooks/stripe",
            content=b"",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_stripe_webhook_no_auth_required(self, client):
        response = await client.post(
            "/api/v1/webhooks/stripe",
            json={"type": "customer.subscription.deleted"},
        )
        assert response.status_code == 200
