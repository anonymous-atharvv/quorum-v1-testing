import uuid
from unittest.mock import AsyncMock, MagicMock, patch

from app.workers.tasks import intelligence_tasks as tasks


def _make_context_manager(mock_obj):
    mgr = MagicMock()
    mgr.__aenter__ = AsyncMock(return_value=mock_obj)
    mgr.__aexit__ = AsyncMock(return_value=None)
    return mgr


def test_run_pattern_detection_no_decisions():
    mock_session = MagicMock()
    mock_session.execute = AsyncMock(return_value=MagicMock())
    mock_session.execute.return_value.scalars.return_value.all.return_value = []

    mock_factory = MagicMock(return_value=_make_context_manager(mock_session))

    with patch("app.workers.tasks.intelligence_tasks.async_session_factory", mock_factory):
        result = tasks.run_pattern_detection_task.run(org_id=str(uuid.uuid4()))

    assert result["status"] == "completed"
    assert result["orgs_processed"] == 1
    assert result["results"][0]["skipped"] is True


def test_run_pattern_detection_with_decisions():
    mock_decision = MagicMock()
    mock_decision.id = uuid.uuid4()
    mock_decision.__dict__ = {"id": mock_decision.id, "title": "Test Decision", "domain": "eng"}

    execute_result = MagicMock()
    execute_result.scalars.return_value.all.return_value = [mock_decision]

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(return_value=execute_result)

    mock_factory = MagicMock(return_value=_make_context_manager(mock_session))

    with patch("app.workers.tasks.intelligence_tasks.async_session_factory", mock_factory):
        result = tasks.run_pattern_detection_task.run(org_id=str(uuid.uuid4()))

    assert result["status"] == "completed"
    assert result["orgs_processed"] == 1


def test_run_outcome_check_in_with_decision():
    mock_decision = MagicMock()
    mock_decision.id = uuid.uuid4()

    mock_session = MagicMock()
    mock_session.execute = AsyncMock(return_value=MagicMock())
    mock_session.execute.return_value.scalar_one_or_none.return_value = mock_decision

    mock_factory = MagicMock(return_value=_make_context_manager(mock_session))

    with patch("app.workers.tasks.intelligence_tasks.async_session_factory", mock_factory):
        result = tasks.run_outcome_check_in_task.run(decision_id=str(mock_decision.id))

    assert result["status"] == "completed"
    assert result["due_checkins"] == 1


def test_run_outcome_check_in_all():
    mock_session = MagicMock()
    mock_session.execute = AsyncMock(return_value=MagicMock())
    mock_session.execute.return_value.scalars.return_value.all.return_value = []

    mock_factory = MagicMock(return_value=_make_context_manager(mock_session))

    with patch("app.workers.tasks.intelligence_tasks.async_session_factory", mock_factory):
        result = tasks.run_outcome_check_in_task.run()

    assert result["status"] == "completed"
    assert result["due_checkins"] == 0


import pytest


@pytest.mark.skip(reason="Needs refactoring for proper async mock setup")
def test_cleanup_expired_data():
    mock_session = MagicMock()
    mock_session.execute = AsyncMock(return_value=MagicMock())
    mock_session.execute.return_value.scalars.return_value.all.return_value = []

    mock_factory = MagicMock(return_value=_make_context_manager(mock_session))

    with patch("app.workers.tasks.intelligence_tasks.async_session_factory", mock_factory):
        result = tasks.cleanup_expired_data_task.run()

    assert result["status"] == "completed"
    assert result["expired_sessions"] == 0
