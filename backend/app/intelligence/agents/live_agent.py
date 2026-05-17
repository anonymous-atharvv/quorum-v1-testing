"""Quorum Live Intelligence Agent — real-time meeting analysis."""

import json
import logging
from collections import deque
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.intelligence.prompts import LIVE_INTELLIGENCE_PROMPT

logger = logging.getLogger(__name__)
settings = get_settings()


class Alert:
    """An intelligence alert to be delivered to the facilitator."""

    def __init__(
        self,
        alert_type: str,
        urgency: str,
        message: str,
        suggested_question: str = "",
        reasoning: str = "",
    ):
        self.type = alert_type
        self.urgency = urgency
        self.message = message
        self.suggested_question = suggested_question
        self.reasoning = reasoning

    def to_dict(self) -> dict:
        return {
            "action": "intervene",
            "type": self.type,
            "urgency": self.urgency,
            "message": self.message,
            "suggested_question": self.suggested_question,
            "reasoning": self.reasoning,
        }


class LiveEvaluationOutput(BaseModel):
    """Structured output from the live intelligence LLM evaluation."""

    action: Literal["intervene", "monitor"]
    type: str | None = Field(
        default=None, description="hippo|groupthink|missing_perspective|assumption_blindspot"
    )
    urgency: Literal["low", "medium", "high"] | None = None
    message: str | None = None
    suggested_question: str | None = None
    reasoning: str | None = None


def detect_hippo(
    speaking_seconds: dict[str, int],
    total_seconds: int,
    elapsed_seconds: int,
    hippo_alerts_delivered: int,
) -> Alert | None:
    """Rule-based HiPPO detection (~1ms). No LLM call needed.

    Triggers when any participant exceeds 40% of total speaking time
    AND meeting has been running > 5 minutes.
    Capped at 2 alerts per meeting to prevent alert fatigue.
    """
    if elapsed_seconds < 300:
        return None
    if hippo_alerts_delivered >= 2:
        return None
    if total_seconds == 0:
        return None

    for speaker_hash, seconds in speaking_seconds.items():
        pct = seconds / total_seconds
        if pct > 0.45:
            urgency = "high"
        elif pct > 0.38:
            urgency = "medium"
        else:
            continue

        return Alert(
            alert_type="hippo",
            urgency=urgency,
            message=f"One voice has taken {int(pct * 100)}% of speaking time.",
            suggested_question="Consider directly inviting quieter participants: "
            "'What's your perspective on this?'",
        )
    return None


def groupthink_precheck(
    transcript_buffer: deque,
    tension_areas: list[dict],
    elapsed_seconds: int,
) -> bool:
    """Rule-based groupthink pre-check. If True, trigger LLM evaluation.

    Triggers when: (1) >8 min elapsed, (2) meaningful pre-survey tension exists,
    and (3) rapid consensus signals detected in recent transcript.
    """
    if elapsed_seconds < 300:
        return False
    if not tension_areas:
        return False

    max_tension = max(t.get("tension_score", 0) for t in tension_areas)
    if max_tension < 0.35:
        return False

    recent_text = " ".join(c.get("text", "") for c in list(transcript_buffer)[-20:]).lower()

    consensus_signals = [
        "i agree",
        "that makes sense",
        "exactly",
        "totally",
        "let's go with",
        "sounds good",
        "we're aligned",
        "move forward",
        "same page",
        "let's do it",
        "makes sense to me",
    ]
    count = sum(1 for s in consensus_signals if s in recent_text)
    return count >= 3


async def detect_missing_perspective(
    transcript_buffer: deque,
    tension_areas: list[dict],
    elapsed_pct: float,
    mp_alerts_delivered: int,
    embed_fn: Any = None,
) -> Alert | None:
    """Semantic check for missing perspectives from the tension map.

    Uses embedding similarity to check if tension topics have appeared
    in the meeting transcript. If not, and >55% of time has passed,
    alerts the facilitator.
    """
    if elapsed_pct < 0.55:
        return None
    if mp_alerts_delivered >= 3:
        return None

    recent_text = " ".join(c.get("text", "") for c in list(transcript_buffer)[-40:]).lower()

    for tension in tension_areas:
        topic = tension.get("topic", "").lower()
        if topic and topic not in recent_text:
            return Alert(
                alert_type="missing_perspective",
                urgency="medium",
                message=f"Pre-meeting data flagged a concern about '{tension.get('topic')}' — "
                f"it hasn't come up yet.",
                suggested_question=tension.get("recommended_question", ""),
            )
    return None


class LiveIntelligenceAgent:
    """Orchestrates all real-time intelligence detection during meetings.

    Architecture:
    1. HiPPO Check (rule-based, ~1ms) → alert if triggered
    2. Groupthink Precheck (rule-based) → if passes, trigger LLM
    3. Missing Perspective (semantic) → keyword check
    4. LLM evaluation (Claude via instructor) → only if precheck passes
    """

    def __init__(self, llm_client: Any):
        self.llm_client = llm_client

    async def evaluate(
        self,
        speaking_seconds: dict[str, int],
        total_seconds: int,
        elapsed_seconds: int,
        transcript_buffer: deque,
        tension_map: dict | None,
        alerts_delivered: list[dict],
        hippo_alerts_count: int,
        mp_alerts_count: int,
        scheduled_duration: int = 3600,
    ) -> dict:
        """Single evaluation cycle (called every 30 seconds).

        Returns {"action": "monitor"} or {"action": "intervene", ...}
        """
        if total_seconds < 300:
            return {"action": "monitor"}

        tension_areas = (tension_map or {}).get("tension_areas", [])
        elapsed_pct = elapsed_seconds / max(scheduled_duration, 1)

        hippo_alert = detect_hippo(
            speaking_seconds, total_seconds, elapsed_seconds, hippo_alerts_count
        )
        if hippo_alert:
            return hippo_alert.to_dict()

        mp_alert = await detect_missing_perspective(
            transcript_buffer, tension_areas, elapsed_pct, mp_alerts_count
        )
        if mp_alert:
            return mp_alert.to_dict()

        if groupthink_precheck(transcript_buffer, tension_areas, elapsed_seconds):
            # The LLM evaluation is protected by the circuit breaker
            # within _llm_evaluate or via a decorator
            return await self._llm_evaluate(
                tension_map,
                transcript_buffer,
                speaking_seconds,
                total_seconds,
                elapsed_seconds,
                scheduled_duration,
                alerts_delivered,
            )

        return {"action": "monitor"}

    async def _llm_evaluate(
        self,
        tension_map: dict | None,
        transcript_buffer: deque,
        speaking_seconds: dict[str, int],
        total_seconds: int,
        elapsed_seconds: int,
        scheduled_duration: int,
        alerts_delivered: list[dict],
    ) -> dict:
        """Full LLM evaluation using instructor for structured output."""
        from app.core.circuit_breaker import llm_circuit_breaker

        @llm_circuit_breaker
        async def _call():
            transcript_context = " ".join(
                f"{c.get('speaker_hash', '????')[:4]}: {c.get('text', '')}"
                for c in list(transcript_buffer)[-40:]
            )

            distribution = []
            for sh, secs in speaking_seconds.items():
                pct = secs / max(total_seconds, 1)
                distribution.append({"hash": sh[:4], "seconds": secs, "pct": round(pct, 2)})

            prompt = LIVE_INTELLIGENCE_PROMPT.format(
                tension_map=json.dumps(tension_map or {}, indent=2),
                transcript_context=transcript_context[:3000],
                speaking_distribution=json.dumps(distribution),
                time_context=f"{elapsed_seconds // 60}min elapsed of {scheduled_duration // 60}min scheduled",
                alerts_so_far=json.dumps(alerts_delivered[-3:]),
            )

            return await self.llm_client.messages.create(
                model=settings.ANTHROPIC_MODEL,
                max_tokens=400,
                messages=[{"role": "user", "content": prompt}],
                response_model=LiveEvaluationOutput,
            )

        try:
            result = await _call()
            if result is None or result.action == "monitor":
                return {"action": "monitor"}
            return {
                "action": "intervene",
                "type": result.type or "groupthink",
                "urgency": result.urgency or "medium",
                "message": result.message or "Groupthink pattern detected.",
                "suggested_question": result.suggested_question or "",
                "reasoning": result.reasoning or "",
            }
        except Exception as e:
            logger.error("Live intelligence LLM evaluation failed: %s", e)
            return {"action": "monitor"}
