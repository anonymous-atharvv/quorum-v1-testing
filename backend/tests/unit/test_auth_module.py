import uuid
from unittest.mock import AsyncMock, patch

import pytest

from app.api.auth import (
    CurrentUser,
    _org_name_from_domain,
    _payload_to_current_user,
    get_current_user_from_token,
    require_role,
)
from app.core.exceptions import ForbiddenError


class TestCurrentUser:
    def test_init(self):
        uid = uuid.uuid4()
        oid = uuid.uuid4()
        user = CurrentUser(user_id=uid, org_id=oid, email="test@test.com", role="admin")
        assert user.user_id == uid
        assert user.org_id == oid
        assert user.email == "test@test.com"
        assert user.role == "admin"

    def test_is_admin(self):
        assert CurrentUser(uuid.uuid4(), uuid.uuid4(), "a@b.com", "admin").is_admin is True
        assert CurrentUser(uuid.uuid4(), uuid.uuid4(), "a@b.com", "facilitator").is_admin is False
        assert CurrentUser(uuid.uuid4(), uuid.uuid4(), "a@b.com", "member").is_admin is False

    def test_is_facilitator(self):
        assert CurrentUser(uuid.uuid4(), uuid.uuid4(), "a@b.com", "admin").is_facilitator is True
        assert (
            CurrentUser(uuid.uuid4(), uuid.uuid4(), "a@b.com", "facilitator").is_facilitator is True
        )
        assert CurrentUser(uuid.uuid4(), uuid.uuid4(), "a@b.com", "member").is_facilitator is False


class TestPayloadToCurrentUser:
    def test_valid_payload(self):
        payload = {
            "sub": str(uuid.uuid4()),
            "org_id": str(uuid.uuid4()),
            "email": "test@test.com",
            "role": "admin",
        }
        user = _payload_to_current_user(payload)
        assert user.email == "test@test.com"
        assert user.role == "admin"

    def test_default_role_is_member(self):
        payload = {
            "sub": str(uuid.uuid4()),
            "org_id": str(uuid.uuid4()),
            "email": "test@test.com",
        }
        user = _payload_to_current_user(payload)
        assert user.role == "member"

    def test_missing_sub_raises(self):
        with pytest.raises(ForbiddenError, match="Invalid authentication claims"):
            _payload_to_current_user({"email": "test@test.com"})

    def test_invalid_uuid_raises(self):
        with pytest.raises(ForbiddenError, match="Invalid authentication claims"):
            _payload_to_current_user(
                {
                    "sub": "not-a-uuid",
                    "org_id": str(uuid.uuid4()),
                    "email": "test@test.com",
                }
            )

    def test_none_values_raises(self):
        with pytest.raises(ForbiddenError, match="Invalid authentication claims"):
            _payload_to_current_user(
                {
                    "sub": None,
                    "org_id": str(uuid.uuid4()),
                    "email": "test@test.com",
                }
            )


class TestOrgNameFromDomain:
    def test_simple_domain(self):
        assert _org_name_from_domain("example.com") == "Example Corp"

    def test_subdomain(self):
        assert _org_name_from_domain("sub.example.com") == "Sub Corp"


class TestGetCurrentUserFromToken:
    @pytest.mark.asyncio
    async def test_dev_access_token(self):
        uid = str(uuid.uuid4())
        oid = str(uuid.uuid4())
        with patch(
            "app.api.auth.verify_access_token",
            AsyncMock(
                return_value={
                    "type": "dev_access",
                    "sub": uid,
                    "org_id": oid,
                    "email": "dev@test.com",
                }
            ),
        ):
            user = await get_current_user_from_token("dev-token")
            assert user.email == "dev@test.com"

    @pytest.mark.asyncio
    async def test_non_dev_token_needs_db(self):
        uid = str(uuid.uuid4())
        oid = str(uuid.uuid4())
        with patch(
            "app.api.auth.verify_access_token",
            AsyncMock(return_value={"sub": uid, "org_id": oid, "email": "a@b.com"}),
        ):
            with pytest.raises(ForbiddenError, match="Database session required"):
                await get_current_user_from_token("real-token")


class TestRequireRole:
    def test_require_role_matches(self):
        user = CurrentUser(uuid.uuid4(), uuid.uuid4(), "a@b.com", "admin")
        checker = require_role("admin", "facilitator")
        result = asyncio_run_sync(checker(user))
        assert result is user

    def test_require_role_does_not_match(self):
        user = CurrentUser(uuid.uuid4(), uuid.uuid4(), "a@b.com", "member")
        checker = require_role("admin")
        with pytest.raises(ForbiddenError, match="requires"):
            asyncio_run_sync(checker(user))


def asyncio_run_sync(coro):
    import asyncio

    return asyncio.run(coro)
