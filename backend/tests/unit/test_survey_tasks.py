import uuid
from unittest.mock import AsyncMock, MagicMock, patch

from app.workers.tasks.survey_tasks import (
    generate_survey_questions_task,
    generate_tension_map_task,
    send_survey_invitations_task,
    send_survey_reminders_task,
)


def _make_context_manager(mock_obj):
    mgr = MagicMock()
    mgr.__aenter__ = AsyncMock(return_value=mock_obj)
    mgr.__aexit__ = AsyncMock(return_value=None)
    return mgr


def test_generate_survey_questions_task():
    mid = str(uuid.uuid4())
    result = generate_survey_questions_task(mid)
    assert result["status"] == "completed"
    assert result["meeting_id"] == mid


def test_generate_tension_map_task():
    mid = str(uuid.uuid4())
    result = generate_tension_map_task(mid)
    assert result["status"] == "completed"
    assert result["meeting_id"] == mid


def test_send_survey_invitations_meeting_not_found():
    mock_session = MagicMock()
    mock_session.execute = AsyncMock(return_value=MagicMock())
    mock_session.execute.return_value.scalar_one_or_none.return_value = None

    mock_factory = MagicMock(return_value=_make_context_manager(mock_session))

    with patch("app.workers.tasks.survey_tasks.async_session_factory", mock_factory):
        result = send_survey_invitations_task(str(uuid.uuid4()))

    assert result["status"] == "failed"
    assert result["reason"] == "meeting_not_found"


def test_send_survey_invitations_no_participants():
    mock_meeting = MagicMock()
    mock_meeting.id = uuid.uuid4()

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(
        side_effect=lambda stmt: AsyncMock(
            scalar_one_or_none=MagicMock(return_value=mock_meeting),
            scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[]))),
        )
    )
    mock_session.commit = AsyncMock()

    mock_factory = MagicMock(return_value=_make_context_manager(mock_session))

    with patch("app.workers.tasks.survey_tasks.async_session_factory", mock_factory):
        result = send_survey_invitations_task(str(uuid.uuid4()))

    assert result["status"] == "completed"
    assert result["sent"] == 0


def test_send_survey_reminders_meeting_not_found():
    mock_session = MagicMock()
    mock_session.execute = AsyncMock(return_value=MagicMock())
    mock_session.execute.return_value.scalar_one_or_none.return_value = None

    mock_factory = MagicMock(return_value=_make_context_manager(mock_session))

    with patch("app.workers.tasks.survey_tasks.async_session_factory", mock_factory):
        result = send_survey_reminders_task(str(uuid.uuid4()))

    assert result["status"] == "failed"
    assert result["reason"] == "meeting_not_found"


def test_send_survey_reminders_no_participants():
    mock_meeting = MagicMock()
    mock_meeting.id = uuid.uuid4()

    mock_session = MagicMock()

    def mock_execute(stmt):
        result = MagicMock()
        if "Meeting" in str(type(stmt)):
            result.scalar_one_or_none.return_value = mock_meeting
        else:
            result.scalars.return_value.all.return_value = []
        return result

    mock_session.execute = AsyncMock(side_effect=mock_execute)

    mock_factory = MagicMock(return_value=_make_context_manager(mock_session))

    with patch("app.workers.tasks.survey_tasks.async_session_factory", mock_factory):
        result = send_survey_reminders_task(str(uuid.uuid4()))

    assert result["status"] == "completed"
    assert result["reminded"] == 0
