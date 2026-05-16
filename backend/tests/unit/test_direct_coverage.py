"""Tests that call router function directly to ensure coverage tracking."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4


class TestOutcomeFunctionCoverage:
    """Call record_outcome directly to verify coverage tracking."""

    @pytest.fixture
    def mock_db(self):
        db = MagicMock()

        async def mock_execute(*args, **kwargs):
            return db._execute_result

        db.execute = mock_execute
        db.add = MagicMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_outcome_30d(self, mock_db):
        from app.api.routers.outcomes import record_outcome
        from app.schemas.schemas import OutcomeCreate

        decision_id = uuid4()
        data = OutcomeCreate(
            check_in_period="30d",
            outcome_verdict="correct",
            outcome_description="Worked well",
            what_we_got_right="Good analysis",
        )
        current_user = MagicMock()
        current_user.org_id = uuid4()
        current_user.user_id = uuid4()

        decision = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = decision
        mock_db._execute_result = result

        resp = await record_outcome(decision_id, data, current_user, mock_db)
        assert resp["verdict"] == "correct"

    @pytest.mark.asyncio
    async def test_outcome_90d(self, mock_db):
        from app.api.routers.outcomes import record_outcome
        from app.schemas.schemas import OutcomeCreate

        decision_id = uuid4()
        data = OutcomeCreate(
            check_in_period="90d",
            outcome_verdict="partially_correct",
            outcome_description="Mixed",
        )
        current_user = MagicMock()
        current_user.org_id = uuid4()
        current_user.user_id = uuid4()

        decision = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = decision
        mock_db._execute_result = result

        resp = await record_outcome(decision_id, data, current_user, mock_db)
        assert resp["verdict"] == "partially_correct"

    @pytest.mark.asyncio
    async def test_outcome_180d(self, mock_db):
        from app.api.routers.outcomes import record_outcome
        from app.schemas.schemas import OutcomeCreate

        decision_id = uuid4()
        data = OutcomeCreate(
            check_in_period="180d",
            outcome_verdict="incorrect",
            outcome_description="Failed",
            what_we_missed="Key risk",
            key_assumptions_that_failed=["Growth would continue"],
            lessons_learned="Do better DD",
        )
        current_user = MagicMock()
        current_user.org_id = uuid4()
        current_user.user_id = uuid4()

        decision = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = decision
        mock_db._execute_result = result

        resp = await record_outcome(decision_id, data, current_user, mock_db)
        assert resp["verdict"] == "incorrect"

    @pytest.mark.asyncio
    async def test_outcome_not_found(self, mock_db):
        from app.api.routers.outcomes import record_outcome
        from app.core.exceptions import NotFoundError
        from app.schemas.schemas import OutcomeCreate

        decision_id = uuid4()
        data = OutcomeCreate(
            check_in_period="30d", outcome_verdict="correct", outcome_description="N/A"
        )
        current_user = MagicMock()
        current_user.org_id = uuid4()
        current_user.user_id = uuid4()

        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        mock_db._execute_result = result

        with pytest.raises(NotFoundError):
            await record_outcome(decision_id, data, current_user, mock_db)


class TestOrgFunctionCoverage:
    @pytest.fixture
    def mock_db(self):
        db = MagicMock()

        async def mock_execute(*args, **kwargs):
            return db._execute_result

        db.execute = mock_execute
        db.add = MagicMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_get_org(self, mock_db):
        from app.api.routers.orgs import get_org

        current_user = MagicMock()
        current_user.org_id = uuid4()

        org = MagicMock()
        org.id = uuid4()
        org.name = "TestOrg"
        org.domain = "test.com"
        org.plan = MagicMock()
        org.plan.value = "growth"
        org.seat_count = 10
        org.settings = {"timezone": "UTC"}
        org.created_at = "2025-01-01T00:00:00"

        first_result = MagicMock()
        first_result.scalar_one_or_none.return_value = org

        count_result = MagicMock()
        count_result.scalar.return_value = 5

        mock_db._execute_result = first_result
        mock_db._call_count = 0

        async def tracking_execute(*args, **kwargs):
            mock_db._call_count += 1
            if mock_db._call_count == 2:
                return count_result
            return mock_db._execute_result

        mock_db.execute = tracking_execute

        resp = await get_org(current_user, mock_db)
        assert resp.name == "TestOrg"
        assert resp.seats_used == 5

    @pytest.mark.asyncio
    async def test_get_org_not_found(self, mock_db):
        from app.core.exceptions import NotFoundError
        from app.api.routers.orgs import get_org

        current_user = MagicMock()
        current_user.org_id = uuid4()

        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        mock_db._execute_result = result

        with pytest.raises(NotFoundError):
            await get_org(current_user, mock_db)

    @pytest.mark.asyncio
    async def test_get_org_users(self, mock_db):
        from app.api.routers.orgs import get_org_users

        current_user = MagicMock()
        current_user.org_id = uuid4()

        user1 = MagicMock()
        user1.id = uuid4()
        user1.email = "a@test.com"
        user1.display_name = "User A"
        user1.role = MagicMock()
        user1.role.value = "admin"

        result = MagicMock()
        result.scalars.return_value.all.return_value = [user1]
        mock_db._execute_result = result

        resp = await get_org_users(current_user, mock_db)
        assert len(resp["data"]) == 1

    @pytest.mark.asyncio
    async def test_update_org(self, mock_db):
        from app.schemas.schemas import OrgUpdate
        from app.api.routers.orgs import update_org

        current_user = MagicMock()
        current_user.org_id = uuid4()
        data = OrgUpdate(name="NewName")

        org = MagicMock()
        org.name = "OldName"
        org.settings = {}

        result = MagicMock()
        result.scalar_one_or_none.return_value = org
        mock_db._execute_result = result

        resp = await update_org(data, current_user, mock_db)
        assert resp["updated"] is True
        assert org.name == "NewName"

    @pytest.mark.asyncio
    async def test_update_org_not_found(self, mock_db):
        from app.core.exceptions import NotFoundError
        from app.schemas.schemas import OrgUpdate
        from app.api.routers.orgs import update_org

        current_user = MagicMock()
        current_user.org_id = uuid4()
        data = OrgUpdate(name="NewName")

        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        mock_db._execute_result = result

        with pytest.raises(NotFoundError):
            await update_org(data, current_user, mock_db)


class TestWebhookFunctionCoverage:
    @pytest.mark.asyncio
    async def test_stripe_webhook_unverified(self):
        from app.api.routers.webhooks import stripe_webhook

        request = MagicMock()
        request.body = AsyncMock(return_value=b'{"type": "invoice.paid"}')
        request.headers.get.return_value = None
        resp = await stripe_webhook(request)
        assert resp["acknowledged"] is True
        assert resp["event_type"] == "unverified"

    @pytest.mark.asyncio
    async def test_stripe_verification_failure(self):
        import os

        os.environ["STRIPE_WEBHOOK_SECRET"] = "whsec_test"

        from app.core.config import get_settings
        s = get_settings()
        s.STRIPE_WEBHOOK_SECRET = "whsec_test"
        from app.api.routers.webhooks import stripe_webhook

        request = MagicMock()
        request.body = AsyncMock(return_value=b'{"type": "invoice.paid"}')
        request.headers.get.return_value = "bad_sig"
        from fastapi.responses import Response as FastResponse
        resp = await stripe_webhook(request)
        assert isinstance(resp, FastResponse)
        assert resp.status_code == 400

        s.STRIPE_WEBHOOK_SECRET = ""
