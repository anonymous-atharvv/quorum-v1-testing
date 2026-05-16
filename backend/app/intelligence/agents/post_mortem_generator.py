"""Quorum Post-Mortem Generator — AI-generated structured post-meeting analysis."""

import json
import logging
from typing import Any

from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.intelligence.prompts import POST_MORTEM_PROMPT

logger = logging.getLogger(__name__)
settings = get_settings()


class PostMortemSuccessCriteria(BaseModel):
    day_30: str = Field(default="", validation_alias="30_days")
    day_90: str = Field(default="", validation_alias="90_days")
    day_180: str = Field(default="", validation_alias="180_days")


class PostMortemDecision(BaseModel):
    title: str
    description: str = ""
    options_considered: list[str] = []
    rationale: str = ""
    key_assumptions: list[str] = []
    dissenting_views: str | None = None
    confidence_at_decision: float = 0.0
    success_criteria: PostMortemSuccessCriteria = Field(default_factory=PostMortemSuccessCriteria)


class PostMortemProcessObservations(BaseModel):
    survey_participation: str = ""
    warning_signs_detected: list[str] = []
    what_went_well: str = ""
    suggested_improvement: str = ""


class PostMortemDocument(BaseModel):
    executive_summary: str = ""
    decisions: list[PostMortemDecision] = []
    process_observations: PostMortemProcessObservations = Field(
        default_factory=PostMortemProcessObservations
    )
    open_questions: list[str] = []


class PostMortemGeneratorAgent:
    """Generates structured post-mortem documents after meetings.

    Three purposes:
    1. Capture what was decided and why (accurate record)
    2. Document key assumptions explicitly
    3. Set up concrete outcome measurement criteria
    """

    def __init__(self, llm_client: Any):
        self.llm_client = llm_client

    async def generate(
        self,
        meeting_title: str,
        decisions: list[dict],
        tension_map: dict | None,
        live_events: list[dict],
        duration_minutes: int,
        survey_response_rate: float,
    ) -> PostMortemDocument:
        """Generate a structured post-mortem document."""
        prompt = POST_MORTEM_PROMPT.format(
            meeting_title=meeting_title,
            decisions_json=json.dumps(decisions, indent=2),
            tension_map=json.dumps(tension_map or {}, indent=2),
            live_events=json.dumps(live_events, indent=2),
            duration_minutes=duration_minutes,
            survey_response_rate=f"{survey_response_rate:.0%}",
        )

        try:
            output = await self.llm_client.messages.create(
                model=settings.ANTHROPIC_MODEL,
                max_tokens=2500,
                messages=[{"role": "user", "content": prompt}],
                response_model=PostMortemDocument,
            )
            return output
        except Exception as e:
            logger.error(f"Post-mortem generation failed: {e}")
            raise
