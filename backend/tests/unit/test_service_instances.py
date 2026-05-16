from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.billing_service import billing_service
from app.services.email_service import email_service
from app.services.websocket_manager import WebSocketManager, ws_manager


class TestBillingService:
    @pytest.mark.asyncio
    async def test_create_customer_no_stripe(self):
        mock_org = MagicMock()
        mock_org.id = "org-123"
        result = await billing_service.create_customer(mock_org)
        assert result == "cus_mock_org-123"

    @pytest.mark.asyncio
    async def test_create_customer_with_stripe(self):
        mock_org = MagicMock()
        mock_org.id = "org-123"
        mock_org.name = "Test Corp"
        with patch("app.services.billing_service.stripe_lib") as mock_stripe:
            mock_stripe.Customer.create.return_value = MagicMock(id="cus_stripe_123")
            result = await billing_service.create_customer(mock_org)
            assert result == "cus_stripe_123"
            mock_stripe.Customer.create.assert_called_once_with(
                name="Test Corp", metadata={"org_id": "org-123"}
            )

    @pytest.mark.asyncio
    async def test_create_subscription_no_stripe(self):
        result = await billing_service.create_subscription("cus_123", "price_456", 10)
        assert result == "sub_mock_cus_123"

    @pytest.mark.asyncio
    async def test_create_subscription_with_stripe(self):
        with patch("app.services.billing_service.stripe_lib") as mock_stripe:
            mock_stripe.Subscription.create.return_value = MagicMock(id="sub_stripe_123")
            result = await billing_service.create_subscription("cus_123", "price_456", 10)
            assert result == "sub_stripe_123"
            mock_stripe.Subscription.create.assert_called_once_with(
                customer="cus_123",
                items=[{"price": "price_456", "quantity": 10}],
            )

    @pytest.mark.asyncio
    async def test_update_seats_no_stripe(self):
        result = await billing_service.update_seats("sub_123", 20)
        assert result is None

    @pytest.mark.asyncio
    async def test_update_seats_with_stripe(self):
        with patch("app.services.billing_service.stripe_lib") as mock_stripe:
            mock_stripe.Subscription.retrieve.return_value = {"items": {"data": [{"id": "item_1"}]}}
            await billing_service.update_seats("sub_123", 25)
            mock_stripe.SubscriptionItem.modify.assert_called_once_with("item_1", quantity=25)

    @pytest.mark.asyncio
    async def test_cancel_subscription_no_stripe(self):
        result = await billing_service.cancel_subscription("sub_123")
        assert result is None

    @pytest.mark.asyncio
    async def test_cancel_subscription_with_stripe(self):
        with patch("app.services.billing_service.stripe_lib") as mock_stripe:
            await billing_service.cancel_subscription("sub_stripe_123")
            mock_stripe.Subscription.delete.assert_called_once_with("sub_stripe_123")

    @pytest.mark.asyncio
    async def test_get_portal_url_no_stripe(self):
        result = await billing_service.get_portal_url("cus_123", "https://example.com/return")
        assert result == "https://example.com/return"

    @pytest.mark.asyncio
    async def test_get_portal_url_with_stripe(self):
        with patch("app.services.billing_service.stripe_lib") as mock_stripe:
            mock_session = MagicMock()
            mock_session.url = "https://stripe.com/portal"
            mock_stripe.billing_portal.Session.create.return_value = mock_session
            result = await billing_service.get_portal_url("cus_123", "https://example.com/return")
            assert result == "https://stripe.com/portal"
            mock_stripe.billing_portal.Session.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_checkout_url_no_stripe(self):
        result = await billing_service.get_checkout_url(
            "price_123",
            "cus_123",
            "https://example.com/success",
            "https://example.com/cancel",
        )
        assert result == "https://example.com/success"

    @pytest.mark.asyncio
    async def test_get_checkout_url_with_stripe(self):
        with patch("app.services.billing_service.stripe_lib") as mock_stripe:
            mock_session = MagicMock()
            mock_session.url = "https://stripe.com/checkout"
            mock_stripe.checkout.Session.create.return_value = mock_session
            result = await billing_service.get_checkout_url(
                "price_123",
                "cus_123",
                "https://example.com/success",
                "https://example.com/cancel",
            )
            assert result == "https://stripe.com/checkout"
            mock_stripe.checkout.Session.create.assert_called_once()


class TestEmailService:
    @pytest.mark.asyncio
    async def test_send_survey_invitation(self):
        from datetime import datetime

        result = await email_service.send_survey_invitation(
            "user@example.com",
            "Sprint Retro",
            "Alice",
            "https://example.com/survey",
            datetime(2026, 6, 1),
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_send_survey_reminder(self):
        from datetime import datetime

        result = await email_service.send_survey_reminder(
            "user@example.com",
            "Sprint Retro",
            "https://example.com/survey",
            datetime(2026, 6, 1),
            "50_pct",
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_send_facilitator_brief_ready(self):
        result = await email_service.send_facilitator_brief_ready(
            "facilitator@example.com",
            "Sprint Retro",
            "https://example.com/brief",
            0.75,
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_send_outcome_checkin(self):
        result = await email_service.send_outcome_checkin(
            "user@example.com",
            "New Feature",
            "30_day",
            "https://example.com/checkin",
            ["assumption 1"],
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_send_magic_link(self):
        result = await email_service.send_magic_link(
            "user@example.com", "https://example.com/survey"
        )
        assert result is True


class TestWebSocketManager:
    def test_init(self):
        mgr = WebSocketManager()
        assert mgr.connections == {}

    @pytest.mark.asyncio
    async def test_connect(self):
        mgr = WebSocketManager()
        mock_ws = AsyncMock()
        await mgr.connect("session-1", mock_ws)
        assert "session-1" in mgr.connections
        assert mock_ws in mgr.connections["session-1"]
        mock_ws.accept.assert_called_once()

    def test_disconnect_removes_connection(self):
        mgr = WebSocketManager()
        mock_ws = MagicMock()
        mgr.connections["session-1"] = [mock_ws]
        mgr.disconnect("session-1", mock_ws)
        assert "session-1" not in mgr.connections

    def test_disconnect_removes_only_matching(self):
        mgr = WebSocketManager()
        ws1, ws2 = MagicMock(), MagicMock()
        mgr.connections["session-1"] = [ws1, ws2]
        mgr.disconnect("session-1", ws1)
        assert mgr.connections["session-1"] == [ws2]

    def test_disconnect_unknown_session(self):
        mgr = WebSocketManager()
        mgr.disconnect("unknown", MagicMock())
        assert mgr.connections == {}

    @pytest.mark.asyncio
    async def test_send_personal_message(self):
        mgr = WebSocketManager()
        mock_ws = AsyncMock()
        await mgr.send_personal_message({"key": "value"}, mock_ws)
        mock_ws.send_json.assert_called_once_with({"key": "value"})

    @pytest.mark.asyncio
    async def test_send_personal_message_error(self):
        mgr = WebSocketManager()
        mock_ws = AsyncMock()
        mock_ws.send_json = AsyncMock(side_effect=Exception("ws error"))
        await mgr.send_personal_message({"key": "value"}, mock_ws)
        mock_ws.send_json.assert_called_once()

    @pytest.mark.asyncio
    async def test_broadcast(self):
        mgr = WebSocketManager()
        ws1, ws2 = AsyncMock(), AsyncMock()
        mgr.connections["session-1"] = [ws1, ws2]
        await mgr.broadcast("session-1", {"msg": "hello"})
        ws1.send_json.assert_called_once_with({"msg": "hello"})
        ws2.send_json.assert_called_once_with({"msg": "hello"})

    @pytest.mark.asyncio
    async def test_broadcast_handles_dead_connections(self):
        mgr = WebSocketManager()
        live_ws = AsyncMock()
        dead_ws = MagicMock()
        dead_ws.send_json = AsyncMock(side_effect=Exception("dead"))
        mgr.connections["session-1"] = [live_ws, dead_ws]
        await mgr.broadcast("session-1", {"msg": "hello"})
        assert dead_ws not in mgr.connections["session-1"]
        assert live_ws in mgr.connections["session-1"]

    @pytest.mark.asyncio
    async def test_broadcast_empty_session(self):
        mgr = WebSocketManager()
        await mgr.broadcast("empty", {"msg": "hello"})

    @pytest.mark.asyncio
    async def test_broadcast_json(self):
        mgr = WebSocketManager()
        ws1, ws2 = AsyncMock(), AsyncMock()
        mgr.connections["session-1"] = [ws1, ws2]
        await mgr.broadcast_json("session-1", '{"msg": "hello"}')
        ws1.send_text.assert_called_once_with('{"msg": "hello"}')
        ws2.send_text.assert_called_once_with('{"msg": "hello"}')

    @pytest.mark.asyncio
    async def test_broadcast_json_handles_dead(self):
        mgr = WebSocketManager()
        live_ws = AsyncMock()
        dead_ws = MagicMock()
        dead_ws.send_text = AsyncMock(side_effect=Exception("dead"))
        mgr.connections["session-1"] = [live_ws, dead_ws]
        await mgr.broadcast_json("session-1", '{"msg": "hello"}')
        assert dead_ws not in mgr.connections["session-1"]
        assert live_ws in mgr.connections["session-1"]

    def test_singleton(self):
        assert ws_manager is ws_manager

    @pytest.mark.asyncio
    async def test_start_intelligence_evaluation(self):
        from app.services.stt_service import MeetingStreamProcessor

        msp = MeetingStreamProcessor("s1", "m1")
        msp._eval_task = None
        with patch("app.services.stt_service.ws_manager"):
            with patch("asyncio.create_task") as mock_task:
                await msp.start_intelligence_evaluation()
                mock_task.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_intelligence_evaluation_already_running(self):
        from app.services.stt_service import MeetingStreamProcessor

        msp = MeetingStreamProcessor("s1", "m1")
        existing_task = MagicMock()
        msp._eval_task = existing_task
        with patch("app.services.stt_service.ws_manager"):
            with patch("asyncio.create_task") as mock_task:
                await msp.start_intelligence_evaluation()
                assert msp._eval_task is existing_task
                mock_task.assert_not_called()

    @pytest.mark.asyncio
    async def test_evaluate_groupthink_triggers_llm(self):
        from app.services.stt_service import MeetingStreamProcessor

        msp = MeetingStreamProcessor("s1", "m1")
        msp.transcript_buffer = "irrelevant"
        with patch("app.services.stt_service.ws_manager"):
            with patch("app.intelligence.agents.live_agent.detect_hippo", return_value=None):
                with patch(
                    "app.intelligence.agents.live_agent.groupthink_precheck", return_value=True
                ):
                    with patch.object(
                        msp, "_llm_evaluate", AsyncMock(return_value={"action": "intervene"})
                    ):
                        result = await msp._evaluate()
                        assert result["action"] == "intervene"

    @pytest.mark.asyncio
    async def test_evaluate_missing_perspective(self):
        from app.services.stt_service import MeetingStreamProcessor

        msp = MeetingStreamProcessor("s1", "m1")
        mock_alert = MagicMock()
        mock_alert.to_dict.return_value = {"action": "intervene", "type": "missing_perspective"}
        with patch("app.services.stt_service.ws_manager"):
            with patch("app.intelligence.agents.live_agent.detect_hippo", return_value=None):
                with patch(
                    "app.intelligence.agents.live_agent.groupthink_precheck", return_value=False
                ):
                    with patch(
                        "app.intelligence.agents.live_agent.detect_missing_perspective",
                        AsyncMock(return_value=mock_alert),
                    ):
                        result = await msp._evaluate()
                        assert result["action"] == "intervene"
                        assert msp.mp_alerts_count == 1
