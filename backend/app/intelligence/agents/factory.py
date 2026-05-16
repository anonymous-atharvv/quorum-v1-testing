from typing import Any

import instructor
from anthropic import AsyncAnthropic

from app.core.config import get_settings
from app.intelligence.agents.post_mortem_generator import PostMortemGeneratorAgent
from app.intelligence.agents.survey_designer import SurveyDesignerAgent
from app.intelligence.agents.tension_analyst import TensionAnalystAgent
from app.intelligence.mock_ai import MockAI

settings = get_settings()


class AgentFactory:
    _anthropic_client = None

    @classmethod
    def get_anthropic_client(cls):
        if not cls._anthropic_client and settings.ANTHROPIC_API_KEY:
            raw = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
            cls._anthropic_client = instructor.from_anthropic(
                raw, mode=instructor.Mode.ANTHROPIC_JSON
            )
        return cls._anthropic_client

    @classmethod
    def get_survey_designer(cls) -> Any:
        client = cls.get_anthropic_client()
        if client:
            return SurveyDesignerAgent(client)
        return MockAgent("survey_designer")

    @classmethod
    def get_tension_analyst(cls) -> Any:
        client = cls.get_anthropic_client()
        if client:
            return TensionAnalystAgent(client)
        return MockAgent("tension_analyst")

    @classmethod
    def get_post_mortem_generator(cls) -> Any:
        client = cls.get_anthropic_client()
        if client:
            return PostMortemGeneratorAgent(client)
        return MockAgent("post_mortem_generator")

    @classmethod
    def get_pattern_detector(cls) -> Any:
        from app.intelligence.agents.pattern_detector import PatternDetectorAgent

        client = cls.get_anthropic_client()
        if client:
            return PatternDetectorAgent(client)
        return MockAgent("pattern_detector")

    @classmethod
    def get_live_intelligence(cls) -> Any:
        from app.intelligence.agents.live_agent import LiveIntelligenceAgent

        client = cls.get_anthropic_client()
        if client:
            return LiveIntelligenceAgent(client)
        return LiveIntelligenceAgent(MockAgent("live_intelligence"))

    @classmethod
    def get_perspective_detector(cls) -> Any:
        from app.intelligence.agents.perspective_detector import PerspectiveDetectorAgent
        from app.services.embedding_service import embedding_service

        client = cls.get_anthropic_client()
        if client:
            return PerspectiveDetectorAgent(client, embed_fn=embedding_service.embed)
        return PerspectiveDetectorAgent(None, embed_fn=None)


class MockMessages:
    """Mock for instructor.client.messages.create pattern."""

    async def create(self, *args, **kwargs) -> Any:
        return None


class MockAgent:
    """A wrapper that routes calls to MockAI."""

    def __init__(self, agent_type: str):
        self.agent_type = agent_type
        self.messages = MockMessages()

    async def generate(self, *args, **kwargs) -> Any:
        if self.agent_type == "survey_designer":
            return await MockAI.generate_survey(
                kwargs.get("meeting_title", "Meeting"), kwargs.get("meeting_description", "")
            )
        elif self.agent_type == "tension_analyst":
            response_rate = float(kwargs.get("response_rate", 0.0))
            if response_rate < 0.30:
                return None, "insufficient_responses"
            output = await MockAI.generate_tension_map(kwargs.get("responses", []))
            if response_rate < 0.50:
                output.confidence = min(output.confidence, 0.40)
                output.confidence_caveat = (
                    f"Only {int(response_rate * 100)}% of participants responded. "
                    "This map may not represent the full group."
                )
                return output, "low_confidence"
            return output, "ok"
        elif self.agent_type == "post_mortem_generator":
            return await MockAI.generate_post_mortem(kwargs.get("meeting_title", "Meeting"))
        return None

    async def detect(self, *args, **kwargs) -> Any:
        if self.agent_type == "pattern_detector":
            return []
        return None

    async def evaluate(self, *args, **kwargs) -> dict:
        return {"action": "monitor"}
