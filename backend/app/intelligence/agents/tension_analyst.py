"""Quorum Tension Analyst Agent — synthesizes anonymous survey data into Tension Map."""

import json
import logging
from typing import Any

from app.core.config import get_settings
from app.intelligence.prompts import TENSION_ANALYST_PROMPT
from app.schemas.schemas import TensionMapOutput

logger = logging.getLogger(__name__)
settings = get_settings()


class TensionAnalystAgent:
    """Analyzes anonymous survey responses to produce a Tension Map.

    CRITICAL: This agent is architecturally incapable of de-anonymizing respondents.
    It receives only hashed IDs. The prompt explicitly forbids verbatim quotes.

    Response rate handling:
    - < 30%: Refuse to generate (insufficient data)
    - 30-50%: Generate with low-confidence flag
    - >= 50%: Generate normally
    """

    def __init__(self, llm_client: Any):
        self.llm_client = llm_client

    async def generate(
        self,
        meeting_context: dict,
        question_set: list[dict],
        responses: list[dict],
        response_rate: float,
        past_tension_maps: list[dict] | None = None,
    ) -> tuple[TensionMapOutput | None, str]:
        """Generate tension map from survey responses.

        Returns:
            (output, status) where status is 'ok', 'low_confidence', or 'insufficient_responses'
        """
        # Response rate gate
        if response_rate < 0.30:
            return None, "insufficient_responses"

        prompt = TENSION_ANALYST_PROMPT.format(
            meeting_context=json.dumps(meeting_context, indent=2),
            question_set=json.dumps(question_set, indent=2),
            responses=json.dumps(self._sanitize_responses(responses), indent=2),
            response_rate=f"{response_rate:.0%}",
            past_tension_maps=json.dumps(past_tension_maps or [], indent=2),
        )

        try:
            output = await self.llm_client.messages.create(
                model=settings.ANTHROPIC_MODEL,
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
                response_model=TensionMapOutput,
            )

            # Apply low-confidence flag if response rate is below threshold
            if response_rate < 0.50:
                output.confidence = min(output.confidence, 0.40)
                output.confidence_caveat = (
                    f"Only {int(response_rate * 100)}% of participants responded. "
                    "This map may not represent the full group."
                )
                return output, "low_confidence"

            return output, "ok"

        except Exception as e:
            logger.error(f"Tension map generation failed: {e}")
            raise

    def _sanitize_responses(self, responses: list[dict]) -> list[dict]:
        """Ensure no identifying information leaks into the prompt.

        Strips any fields that could identify individuals.
        Only keeps: question_id, answer, confidence.
        """
        sanitized = []
        for resp in responses:
            sanitized.append(
                {
                    "respondent": resp.get("respondent_hash", "anonymous")[:8],
                    "answers": [
                        {
                            "question_id": a.get("question_id"),
                            "answer": a.get("answer"),
                            "confidence": a.get("confidence"),
                        }
                        for a in resp.get("responses", [])
                    ],
                }
            )
        return sanitized
