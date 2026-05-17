import pytest
from unittest.mock import AsyncMock, MagicMock
from app.intelligence.agents.perspective_detector import PerspectiveDetectorAgent

class TestPerspectiveDetectorAgent:
    @pytest.mark.asyncio
    async def test_detect_missing_too_early(self):
        agent = PerspectiveDetectorAgent(MagicMock())
        result = await agent.detect_missing([], "transcript", 0.5, 0)
        assert result is None

    @pytest.mark.asyncio
    async def test_detect_missing_max_alerts(self):
        agent = PerspectiveDetectorAgent(MagicMock())
        result = await agent.detect_missing([], "transcript", 0.6, 3)
        assert result is None

    @pytest.mark.asyncio
    async def test_detect_missing_no_tension(self):
        agent = PerspectiveDetectorAgent(MagicMock())
        result = await agent.detect_missing([], "transcript", 0.6, 0)
        assert result is None

    @pytest.mark.asyncio
    async def test_detect_with_keywords_found(self):
        agent = PerspectiveDetectorAgent(MagicMock())
        tension_areas = [{"topic": "budget", "recommended_question": "what about budget?"}]
        result = await agent.detect_missing(tension_areas, "we discussed the budget today", 0.6, 0)
        assert result is None

    @pytest.mark.asyncio
    async def test_detect_with_keywords_missing(self):
        agent = PerspectiveDetectorAgent(MagicMock())
        tension_areas = [{"topic": "budget", "recommended_question": "what about budget?"}]
        result = await agent.detect_missing(tension_areas, "we discussed other things", 0.6, 0)
        assert result is not None
        assert result["type"] == "missing_perspective"
        assert "budget" in result["message"]

    @pytest.mark.asyncio
    async def test_detect_with_embeddings_missing(self):
        mock_embed = AsyncMock(return_value=[[1.0, 0.0], [0.0, 1.0]])
        agent = PerspectiveDetectorAgent(MagicMock(), embed_fn=mock_embed)
        tension_areas = [{"topic": "budget", "summary": "money", "recommended_question": "q?"}]
        mock_embed.side_effect = [
            [[1.0, 0.0]], # for topic_texts
            [[0.0, 1.0]]  # for transcript_text
        ]
        result = await agent.detect_missing(tension_areas, "irrelevant", 0.6, 0)
        assert result is not None
        assert result["type"] == "missing_perspective"

    @pytest.mark.asyncio
    async def test_detect_with_embeddings_error_fallback(self):
        mock_embed = AsyncMock(side_effect=Exception("embedding failed"))
        agent = PerspectiveDetectorAgent(MagicMock(), embed_fn=mock_embed)
        tension_areas = [{"topic": "budget", "recommended_question": "q?"}]
        result = await agent.detect_missing(tension_areas, "other things", 0.6, 0)
        assert result is not None
        assert result["type"] == "missing_perspective"
