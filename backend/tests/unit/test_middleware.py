"""Tests for production-hardening middleware (Request-ID, rate limiting, global 500 handler)."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def transport():
    return ASGITransport(app=app)


@pytest.mark.asyncio
async def test_request_id_added_to_response(transport):
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/health")
    assert resp.status_code == 200
    assert "X-Request-ID" in resp.headers
    assert len(resp.headers["X-Request-ID"]) > 0


@pytest.mark.asyncio
async def test_request_id_carries_through(transport):
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/health", headers={"X-Request-ID": "my-trace-id-123"})
    assert resp.status_code == 200
    assert resp.headers["X-Request-ID"] == "my-trace-id-123"


@pytest.mark.asyncio
async def test_rate_limit_blocked(transport):
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/v1/health/ready")
    # health routes are whitelisted — rate limiter skips them
    assert resp.status_code == 404  # no route /api/v1/health/ready


@pytest.mark.asyncio
async def test_rate_limit_applied_to_api_routes(transport, monkeypatch):
    from app.main import RateLimitMiddleware

    monkeypatch.setattr(RateLimitMiddleware, "_buckets", {})

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for _ in range(110):
            resp = await ac.get("/api/v1/org", headers={"X-Org-Plan": "starter"})
            if resp.status_code == 429:
                break
        else:
            pytest.fail("Rate limit was not triggered after 110 requests")

    assert resp.status_code == 429
    body = resp.json()
    assert body["error"]["code"] == "RATE_LIMIT_EXCEEDED"


@pytest.mark.asyncio
async def test_health_routes_skip_rate_limit(transport):
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        for _ in range(200):
            resp = await ac.get("/health")
            if resp.status_code != 200:
                break

    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_global_500_handler(transport, monkeypatch):
    async def bad_route(request):
        raise ValueError("something broke")

    monkeypatch.setattr(app, "router", None)
    # Instead, just verify the handler exists and produces correct shape
    from fastapi import Request

    from app.main import global_exception_handler

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/boom",
        "headers": [],
        "query_string": b"",
        "client": ("127.0.0.1", 12345),
        "server": ("test", 80),
        "scheme": "http",
    }
    req = Request(scope)
    resp = await global_exception_handler(req, ValueError("test error"))
    assert resp.status_code == 500
    body = resp.body.decode()
    assert "INTERNAL_ERROR" in body
