from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.stt_service import MeetingStreamProcessor


class TestMeetingStreamProcessor:
    @pytest.mark.asyncio
    async def test_init(self):
        msp = MeetingStreamProcessor("session1", "meeting1", {"tension_areas": []})
        assert msp.session_id == "session1"
        assert msp.meeting_id == "meeting1"
        assert msp.tension_map == {"tension_areas": []}
        assert not msp.session_active
        assert msp.total_seconds == 0
        assert msp.hippo_alerts_count == 0

    @pytest.mark.asyncio
    async def test_init_default_tension_map(self):
        msp = MeetingStreamProcessor("s1", "m1")
        assert msp.tension_map == {}

    @pytest.mark.asyncio
    async def test_process_transcript_empty_text(self):
        msp = MeetingStreamProcessor("s1", "m1")
        with patch("app.services.stt_service.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            await msp.process_transcript_chunk("hash1", "", 0, 10)
            assert msp.total_seconds == 0
            assert len(msp.transcript_buffer) == 0

    @pytest.mark.asyncio
    async def test_process_transcript_chunk(self):
        msp = MeetingStreamProcessor("s1", "m1")
        with patch("app.services.stt_service.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            await msp.process_transcript_chunk("hash1", "hello world", 0, 10)
            assert len(msp.transcript_buffer) == 1
            assert msp.speaking_seconds["hash1"] == 10
            assert msp.total_seconds == 10
            assert msp.chunk_index == 1
            # One for transcript_chunk, one for speaking_update
            assert mock_ws.broadcast.call_count == 2

    @pytest.mark.asyncio
    async def test_end_sets_inactive(self):
        msp = MeetingStreamProcessor("s1", "m1")
        msp.session_active = True
        mock_task = AsyncMock()
        msp._eval_task = mock_task
        with patch("app.services.stt_service.ws_manager"):
            await msp.end()
            assert not msp.session_active
            mock_task.cancel.assert_called_once()

    @pytest.mark.asyncio
    async def test_end_no_task(self):
        msp = MeetingStreamProcessor("s1", "m1")
        msp.session_active = True
        msp._eval_task = None
        with patch("app.services.stt_service.ws_manager"):
            await msp.end()
            assert not msp.session_active

    @pytest.mark.asyncio
    async def test_start_sets_active_and_creates_task(self):
        msp = MeetingStreamProcessor("s1", "m1")
        with patch("app.services.stt_service.ws_manager"):
            with patch("asyncio.create_task") as mock_task:
                await msp.start()
                assert msp.session_active
                mock_task.assert_called_once()

    @pytest.mark.asyncio
    async def test_deliver_alert(self):
        msp = MeetingStreamProcessor("s1", "m1")
        with patch("app.services.stt_service.ws_manager") as mock_ws:
            mock_ws.broadcast = AsyncMock()
            await msp._deliver_alert({"type": "hippo", "action": "intervene"})
            assert len(msp.alerts_delivered) == 1
            mock_ws.broadcast.assert_called_once()

    @pytest.mark.asyncio
    async def test_evaluate_hippo(self):
        msp = MeetingStreamProcessor("s1", "m1")
        mock_alert = MagicMock()
        mock_alert.to_dict.return_value = {"type": "hippo", "action": "intervene"}
        with patch("app.services.stt_service.ws_manager"):
            with patch("app.intelligence.agents.live_agent.detect_hippo", return_value=mock_alert):
                result = await msp._evaluate()
                assert result["action"] == "intervene"

    @pytest.mark.asyncio
    async def test_evaluate_monitor(self):
        msp = MeetingStreamProcessor("s1", "m1")
        with patch("app.services.stt_service.ws_manager"):
            with patch("app.intelligence.agents.live_agent.detect_hippo", return_value=None):
                with patch(
                    "app.intelligence.agents.live_agent.groupthink_precheck", return_value=False
                ):
                    with patch(
                        "app.intelligence.agents.live_agent.detect_missing_perspective",
                        AsyncMock(return_value=None),
                    ):
                        result = await msp._evaluate()
                        assert result["action"] == "monitor"

    @pytest.mark.asyncio
    async def test_intelligence_loop_early_exit(self):
        msp = MeetingStreamProcessor("s1", "m1")
        msp.total_seconds = 100
        msp.session_active = False
        with patch("app.services.stt_service.ws_manager"):
            with patch("asyncio.sleep", AsyncMock()):
                with patch.object(msp, "_evaluate", AsyncMock(return_value=None)):
                    await msp._intelligence_evaluation_loop()
                    msp._evaluate.assert_not_called()

    @pytest.mark.asyncio
    async def test_intelligence_loop_skips_when_under_300(self):
        msp = MeetingStreamProcessor("s1", "m1")
        msp.total_seconds = 100
        msp.session_active = True
        with patch("app.services.stt_service.ws_manager"):
            with patch("asyncio.sleep", AsyncMock(side_effect=[None, Exception("stop")])):
                with patch.object(msp, "_evaluate", AsyncMock(return_value=None)) as mock_eval:
                    with pytest.raises(Exception, match="stop"):
                        await msp._intelligence_evaluation_loop()
                    mock_eval.assert_not_called()

    @pytest.mark.asyncio
    async def test_intelligence_loop_delivers_alert(self):
        msp = MeetingStreamProcessor("s1", "m1")
        msp.total_seconds = 600
        msp.session_active = True
        mock_alert = {"action": "intervene", "type": "groupthink"}
        with patch("app.services.stt_service.ws_manager"):
            with patch("asyncio.sleep", AsyncMock(side_effect=[None, Exception("stop")])):
                with patch.object(msp, "_evaluate", AsyncMock(return_value=mock_alert)):
                    with patch.object(msp, "_deliver_alert", AsyncMock()) as mock_deliver:
                        with pytest.raises(Exception, match="stop"):
                            await msp._intelligence_evaluation_loop()
                        mock_deliver.assert_called_once_with(mock_alert)

    @pytest.mark.asyncio
    async def test_llm_evaluate_error_returns_monitor(self):
        msp = MeetingStreamProcessor("s1", "m1")
        with patch("app.services.stt_service.ws_manager"):
            with patch("anthropic.AsyncAnthropic") as mock_anthropic:
                mock_anthropic.side_effect = Exception("no api key")
                result = await msp._llm_evaluate()
                assert result == {"action": "monitor"}

    @pytest.mark.asyncio
    async def test_llm_evaluate_success(self):
        msp = MeetingStreamProcessor("s1", "m1")
        with patch("app.services.stt_service.ws_manager"):
            with patch("anthropic.AsyncAnthropic", return_value=MagicMock()):
                with patch(
                    "app.intelligence.agents.live_agent.LiveIntelligenceAgent._llm_evaluate",
                    AsyncMock(return_value={"action": "intervene"}),
                ):
                    result = await msp._llm_evaluate()
                    assert result == {"action": "intervene"}

    @pytest.mark.asyncio
    async def test_llm_evaluate_no_client(self):
        msp = MeetingStreamProcessor("s1", "m1")
        with patch("app.services.stt_service.ws_manager"):
            with patch("anthropic.AsyncAnthropic", return_value=None):
                result = await msp._llm_evaluate()
                assert result == {"action": "monitor"}
