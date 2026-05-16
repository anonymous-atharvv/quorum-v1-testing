"""Quorum Slack Service — sends notifications via Slack webhooks."""

import json
import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger("quorum.slack_service")

settings = get_settings()


class SlackService:
    """Sends formatted messages to Slack via incoming webhooks."""

    async def send_notification(self, webhook_url: str, message: str, blocks: list[dict] | None = None) -> bool:
        if not webhook_url:
            logger.warning("No webhook URL provided, skipping Slack notification")
            return False
        payload: dict[str, Any] = {"text": message}
        if blocks:
            payload["blocks"] = blocks
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(webhook_url, json=payload, timeout=10.0)
                resp.raise_for_status()
                return True
        except Exception as e:
            logger.error("Slack notification failed: %s", e)
            return False

    async def send_outcome_due(self, webhook_url: str, decision_title: str, period: str, url: str) -> bool:
        message = f":bell: Outcome check-in due for *{decision_title}* ({period}) — {url}"
        return await self.send_notification(webhook_url, message)

    async def send_pattern_alert(self, webhook_url: str, pattern_name: str, description: str) -> bool:
        message = f":chart_with_upwards_trend: Quorum detected a pattern: *{pattern_name}*\n{description}"
        return await self.send_notification(webhook_url, message)

    async def send_live_alert(self, webhook_url: str, alert_type: str, message: str) -> bool:
        emoji = {"hippo": "loudspeaker", "groupthink": "busts_in_silhouette", "missing_perspective": "eyes"}.get(alert_type, "bell")
        payload = f":{emoji}: *{alert_type.replace('_', ' ').title()} Alert*\n{message}"
        return await self.send_notification(webhook_url, payload)


slack_service = SlackService()
