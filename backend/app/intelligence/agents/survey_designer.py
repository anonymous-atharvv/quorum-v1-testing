"""Quorum Survey Designer Agent — AI-powered question generation."""

import json
import logging
from typing import Any

from app.core.config import get_settings
from app.intelligence.prompts import SURVEY_DESIGNER_PROMPT
from app.schemas.schemas import SurveyDesignerOutput

logger = logging.getLogger(__name__)
settings = get_settings()


class SurveyDesignerAgent:
    """Generates targeted, anonymous survey questions from meeting context.

    Quality gates enforce:
    - At least 4 questions
    - Must include an open concern question
    - Must include a falsifiability question
    - All opinion questions have confidence ratings
    """

    def __init__(self, llm_client: Any):
        self.llm_client = llm_client
        self.max_retries = 2

    async def generate(
        self,
        meeting_title: str,
        meeting_description: str,
        agenda_items: list[dict],
        org_context: str = "",
        past_tension_patterns: list[dict] | None = None,
    ) -> SurveyDesignerOutput:
        """Generate survey questions for a meeting."""
        from app.core.circuit_breaker import llm_circuit_breaker

        prompt = SURVEY_DESIGNER_PROMPT.format(
            meeting_title=meeting_title,
            meeting_description=meeting_description,
            agenda_items=json.dumps(agenda_items, indent=2),
            org_context=org_context or "No additional context provided.",
            past_tension_patterns=json.dumps(past_tension_patterns or [], indent=2),
        )

        for attempt in range(self.max_retries + 1):
            try:

                @llm_circuit_breaker
                async def _call():
                    return await self.llm_client.messages.create(
                        model=settings.ANTHROPIC_MODEL,
                        max_tokens=1500,
                        messages=[{"role": "user", "content": prompt}],
                        response_model=SurveyDesignerOutput,
                    )

                output = await _call()
                if output is None:
                    raise RuntimeError("LLM Circuit Breaker is OPEN")

                # Validate quality
                issues = self._validate(output)
                if issues and attempt < self.max_retries:
                    logger.warning(f"Survey quality issues (attempt {attempt + 1}): {issues}")
                    prompt += (
                        f"\n\nPrevious attempt had these issues: {', '.join(issues)}. Fix them."
                    )
                    continue

                return output

            except Exception as e:
                logger.error(f"Survey generation error (attempt {attempt + 1}): {e}")
                if attempt == self.max_retries:
                    raise

        raise RuntimeError("Survey generation failed after all retries")

    def _validate(self, output: SurveyDesignerOutput) -> list[str]:
        """Quality gates — enforce minimum standards."""
        issues = []

        if len(output.questions) < 4:
            issues.append("Too few questions — minimum 4 required")

        if not any(
            "worried" in q.text.lower() or "concern" in q.text.lower() for q in output.questions
        ):
            issues.append("Missing open-ended concern question")

        if not any(
            "change your mind" in q.text.lower() or "wrong" in q.text.lower()
            for q in output.questions
        ):
            issues.append("Missing falsifiability question")

        opinion_qs = [q for q in output.questions if q.type in ("scale_1_10", "multiple_choice")]
        if opinion_qs and not all(q.include_confidence_rating for q in opinion_qs):
            issues.append("Opinion questions missing confidence rating")

        return issues
