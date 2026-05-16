"""Direct unit tests for outcome recording to ensure coverage tracking."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from app.api.routers.outcomes import record_outcome
from app.schemas.schemas import OutcomeCreate


@pytest.mark.asyncio
async def test_outcome_record_not_found():
    decision_id = uuid4()
    data = OutcomeCreate(check_in_period="30d", outcome_verdict="correct", outcome_description="test")
    current_user = MagicMock()
    current_user.org_id = uuid4()
    current_user.user_id = uuid4()
    db = AsyncMock()
    db.execute = AsyncMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db.execute.return_value = result

    from app.core.exceptions import NotFoundError
    with pytest.raises(NotFoundError):
        await record_outcome(decision_id, data, current_user, db)


@pytest.mark.asyncio
@patch("app.api.routers.outcomes.DecisionOutcome")
async def test_outcome_record_30d(mock_outcome_cls):
    decision_id = uuid4()
    data = OutcomeCreate(check_in_period="30d", outcome_verdict="correct", outcome_description="test")
    current_user = MagicMock()
    current_user.org_id = uuid4()
    current_user.user_id = uuid4()
    db = AsyncMock()

    decision = MagicMock()
    decision.id = decision_id
    decision.check_in_30d_sent = False

    result = MagicMock()
    result.scalar_one_or_none.return_value = decision
    db.execute = AsyncMock(return_value=result)
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()

    outcome = MagicMock()
    outcome.id = uuid4()
    outcome.recorded_at = "2025-01-01T00:00:00"
    outcome.outcome_verdict = "correct"
    db.refresh = AsyncMock()
    mock_outcome_cls.return_value = outcome

    resp = await record_outcome(decision_id, data, current_user, db)
    assert resp["verdict"] == "correct"
    assert decision.check_in_30d_sent is True


@pytest.mark.asyncio
@patch("app.api.routers.outcomes.DecisionOutcome")
async def test_outcome_record_90d(mock_outcome_cls):
    decision_id = uuid4()
    data = OutcomeCreate(check_in_period="90d", outcome_verdict="partially_correct", outcome_description="test")
    current_user = MagicMock()
    current_user.org_id = uuid4()
    current_user.user_id = uuid4()
    db = AsyncMock()

    decision = MagicMock()
    decision.check_in_90d_sent = False

    result = MagicMock()
    result.scalar_one_or_none.return_value = decision
    db.execute = AsyncMock(return_value=result)
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()

    outcome = MagicMock()
    outcome.id = uuid4()
    outcome.recorded_at = "2025-01-01T00:00:00"
    outcome.outcome_verdict = "partially_correct"
    mock_outcome_cls.return_value = outcome

    resp = await record_outcome(decision_id, data, current_user, db)
    assert resp["verdict"] == "partially_correct"
    assert decision.check_in_90d_sent is True


@pytest.mark.asyncio
@patch("app.api.routers.outcomes.DecisionOutcome")
async def test_outcome_record_180d(mock_outcome_cls):
    decision_id = uuid4()
    data = OutcomeCreate(check_in_period="180d", outcome_verdict="incorrect", outcome_description="test")
    current_user = MagicMock()
    current_user.org_id = uuid4()
    current_user.user_id = uuid4()
    db = AsyncMock()

    decision = MagicMock()
    decision.check_in_180d_sent = False

    result = MagicMock()
    result.scalar_one_or_none.return_value = decision
    db.execute = AsyncMock(return_value=result)
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()

    outcome = MagicMock()
    outcome.id = uuid4()
    outcome.recorded_at = "2025-01-01T00:00:00"
    outcome.outcome_verdict = "incorrect"
    mock_outcome_cls.return_value = outcome

    resp = await record_outcome(decision_id, data, current_user, db)
    assert resp["verdict"] == "incorrect"
    assert decision.check_in_180d_sent is True
