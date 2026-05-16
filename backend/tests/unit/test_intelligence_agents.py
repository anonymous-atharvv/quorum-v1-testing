from collections import deque
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.intelligence.agents.factory import AgentFactory, MockAgent
from app.intelligence.agents.live_agent import (
    Alert,
    LiveIntelligenceAgent,
    detect_hippo,
    detect_missing_perspective,
    groupthink_precheck,
)
from app.intelligence.agents.pattern_detector import (
    PatternDetectorAgent,
    compute_decision_statistics,
)
from app.schemas.schemas import SurveyDesignerOutput, TensionMapOutput


class TestComputeDecisionStatistics:
    def test_empty_decisions(self):
        stats = compute_decision_statistics([])
        assert stats == {"domain_accuracy": {}, "temporal": {}}

    def test_no_outcomes(self):
        stats = compute_decision_statistics([{"domain": "eng"}])
        assert stats == {"domain_accuracy": {}, "temporal": {}}

    def test_domain_accuracy_below_threshold(self):
        stats = compute_decision_statistics(
            [{"domain": "eng", "outcomes": [{"outcome_verdict": "correct"}]}]
        )
        assert "eng" not in stats["domain_accuracy"]
        assert "temporal" in stats

    def test_domain_accuracy_above_threshold(self):
        decisions = [
            {"domain": "eng", "outcomes": [{"outcome_verdict": "correct"}]} for _ in range(5)
        ]
        stats = compute_decision_statistics(decisions)
        assert stats["domain_accuracy"]["eng"]["n"] == 5
        assert stats["domain_accuracy"]["eng"]["accuracy"] == 1.0
        assert "ci_lower" in stats["domain_accuracy"]["eng"]
        assert "ci_upper" in stats["domain_accuracy"]["eng"]

    def test_overconfidence_below_threshold(self):
        decisions = [
            {"team_confidence": 0.8, "outcomes": [{"outcome_verdict": "correct"}]} for _ in range(5)
        ]
        assert "overconfidence_delta" not in compute_decision_statistics(decisions)

    def test_overconfidence_above_threshold(self):
        decisions = [
            {"team_confidence": 0.9, "outcomes": [{"outcome_verdict": "incorrect"}]}
            for _ in range(10)
        ]
        stats = compute_decision_statistics(decisions)
        assert stats["overconfidence_delta"] == pytest.approx(0.9, abs=0.01)
        assert "calibration_n" in stats

    def test_domain_accuracy_mixed(self):
        decisions = [
            {"domain": "eng", "outcomes": [{"outcome_verdict": "correct"}]} for _ in range(3)
        ] + [{"domain": "eng", "outcomes": [{"outcome_verdict": "incorrect"}]} for _ in range(2)]
        stats = compute_decision_statistics(decisions)
        assert stats["domain_accuracy"]["eng"]["accuracy"] == pytest.approx(0.6, abs=0.01)

    def test_domain_accuracy_correct_score_field(self):
        decisions = [
            {"domain": "product", "outcomes": [{"outcome_verdict": "correct"}]} for _ in range(5)
        ]
        stats = compute_decision_statistics(decisions)
        assert stats["domain_accuracy"]["product"]["n"] == 5
        assert stats["domain_accuracy"]["product"]["accuracy"] == 1.0

    def test_overconfidence_mixed(self):
        decisions = [
            {"team_confidence": 0.8, "outcomes": [{"outcome_verdict": "correct"}]} for _ in range(5)
        ] + [
            {"team_confidence": 0.8, "outcomes": [{"outcome_verdict": "incorrect"}]}
            for _ in range(5)
        ]
        stats = compute_decision_statistics(decisions)
        assert stats["overconfidence_delta"] == pytest.approx(0.3, abs=0.01)
        assert stats["calibration_n"] == 10


class TestPatternDetectorAgent:
    @pytest.mark.asyncio
    async def test_detect_insufficient_decisions(self):
        assert await PatternDetectorAgent(MagicMock()).detect([], None) == []

    @pytest.mark.asyncio
    async def test_detect_success(self):
        from app.intelligence.agents.pattern_detector import DetectedPattern, PatternList

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(
            return_value=PatternList(patterns=[DetectedPattern(name="overconfidence")])
        )
        decisions = [
            {"domain": "eng", "outcomes": [{"outcome_verdict": "correct"}]} for _ in range(5)
        ]
        result = await PatternDetectorAgent(mock_llm).detect(decisions, {})
        assert len(result) == 1
        assert result[0]["name"] == "overconfidence"

    @pytest.mark.asyncio
    async def test_detect_llm_error_returns_empty(self):
        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(side_effect=Exception("API error"))
        decisions = [
            {"domain": "eng", "outcomes": [{"outcome_verdict": "correct"}]} for _ in range(5)
        ]
        result = await PatternDetectorAgent(mock_llm).detect(decisions, {})
        assert result == []

    @pytest.mark.asyncio
    async def test_detect_empty_patterns_returns_empty(self):
        from app.intelligence.agents.pattern_detector import PatternList

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(return_value=PatternList(patterns=[]))
        decisions = [
            {"domain": "eng", "outcomes": [{"outcome_verdict": "correct"}]} for _ in range(5)
        ]
        result = await PatternDetectorAgent(mock_llm).detect(decisions, {})
        assert result == []


class TestLiveAgent:
    def test_alert_to_dict(self):
        alert = Alert("hippo", "high", "message", "question", "reasoning")
        d = alert.to_dict()
        assert d["action"] == "intervene"
        assert d["type"] == "hippo"
        assert d["urgency"] == "high"

    def test_detect_hippo_too_early(self):
        assert detect_hippo({"a": 100}, 200, 200, 0) is None

    def test_detect_hippo_max_alerts(self):
        assert detect_hippo({"a": 100}, 200, 600, 2) is None

    def test_detect_hippo_zero_total(self):
        assert detect_hippo({"a": 0}, 0, 600, 0) is None

    def test_detect_hippo_high_urgency(self):
        alert = detect_hippo({"a": 60, "b": 40}, 100, 600, 0)
        assert alert is not None
        assert alert.type == "hippo"
        assert alert.urgency == "high"

    def test_detect_hippo_medium_urgency(self):
        alert = detect_hippo({"a": 39, "b": 35, "c": 26}, 100, 600, 0)
        assert alert is not None
        assert alert.urgency == "medium"

    def test_detect_hippo_below_threshold(self):
        assert detect_hippo({"a": 30, "b": 35, "c": 35}, 100, 600, 0) is None

    def test_groupthink_precheck_too_early(self):
        assert groupthink_precheck(deque(), [], 300) is False

    def test_groupthink_precheck_no_tension(self):
        assert groupthink_precheck(deque(), [], 500) is False

    def test_groupthink_precheck_low_tension(self):
        areas = [{"tension_score": 0.3}]
        buf = deque([{"text": "i agree"}, {"text": "sounds good"}, {"text": "exactly"}])
        assert groupthink_precheck(buf, areas, 500) is False

    def test_groupthink_precheck_not_enough_signals(self):
        areas = [{"tension_score": 0.5}]
        buf = deque([{"text": "this is fine"}] * 20)
        assert groupthink_precheck(buf, areas, 500) is False

    def test_groupthink_precheck_triggers(self):
        areas = [{"tension_score": 0.5}]
        buf = deque(
            [
                {"text": s}
                for s in ["i agree", "sounds good", "exactly", "totally", "makes sense to me"]
            ]
            + [{"text": "x"}] * 15
        )
        assert groupthink_precheck(buf, areas, 500) is True

    @pytest.mark.asyncio
    async def test_detect_missing_perspective_too_early(self):
        assert await detect_missing_perspective(deque(), [], 0.5, 0) is None

    @pytest.mark.asyncio
    async def test_detect_missing_perspective_max_alerts(self):
        assert await detect_missing_perspective(deque(), [], 0.9, 3) is None

    @pytest.mark.asyncio
    async def test_detect_missing_perspective_found(self):
        buf = deque([{"text": "we need to discuss the budget"}])
        areas = [{"topic": "budget", "recommended_question": "what about budget?"}]
        assert await detect_missing_perspective(buf, areas, 0.9, 0) is None

    @pytest.mark.asyncio
    async def test_detect_missing_perspective_triggers(self):
        buf = deque([{"text": "we need to discuss something"}])
        areas = [{"topic": "budget", "recommended_question": "what about budget?"}]
        alert = await detect_missing_perspective(buf, areas, 0.9, 0)
        assert alert is not None
        assert alert.type == "missing_perspective"

    @pytest.mark.asyncio
    async def test_evaluate_too_early(self):
        agent = LiveIntelligenceAgent(MagicMock())
        result = await agent.evaluate({}, 200, 200, deque(), None, [], 0, 0)
        assert result == {"action": "monitor"}

    @pytest.mark.asyncio
    async def test_evaluate_hippo_triggers(self):
        agent = LiveIntelligenceAgent(MagicMock())
        # total_seconds must be >= 300 to pass early guard; a at 60% triggers hippo
        result = await agent.evaluate({"a": 600, "b": 400}, 1000, 600, deque(), None, [], 0, 0)
        assert result["action"] == "intervene"
        assert result["type"] == "hippo"

    @pytest.mark.asyncio
    async def test_evaluate_missing_perspective_triggers(self):
        agent = LiveIntelligenceAgent(MagicMock())
        tension = {
            "tension_areas": [{"topic": "budget", "recommended_question": "what about budget?"}]
        }
        buf = deque([{"text": "just chatting about weather"}])
        result = await agent.evaluate(
            {"a": 30, "b": 30, "c": 40}, 2000, 2000, buf, tension, [], 0, 0
        )
        assert result["action"] == "intervene"
        assert result["type"] == "missing_perspective"

    @pytest.mark.asyncio
    async def test_evaluate_groupthink_triggers_llm(self):
        from app.intelligence.agents.live_agent import LiveEvaluationOutput

        mock_llm = MagicMock()
        mock_chat = MagicMock()
        mock_completions = MagicMock()
        mock_completions.create = AsyncMock(
            return_value=LiveEvaluationOutput(
                action="intervene",
                type="groupthink",
                urgency="medium",
                message="watch for groupthink",
                suggested_question="What does everyone else think?",
                reasoning="Rapid consensus detected",
            )
        )
        mock_llm.chat = mock_chat
        mock_llm.chat.completions = mock_completions
        agent = LiveIntelligenceAgent(mock_llm)
        tension = {"tension_areas": [{"tension_score": 0.5}]}
        buf = deque(
            [{"text": "irrelevant"}] * 20
            + [{"text": "i agree"}] * 5
            + [{"text": "sounds good"}] * 5
            + [{"text": "exactly"}] * 5
            + [{"text": "totally"}] * 5
        )
        result = await agent.evaluate(
            {"a": 40, "b": 30, "c": 30}, 2000, 600, buf, tension, [], 0, 0
        )
        assert result["action"] == "intervene"
        assert result["type"] == "groupthink"

    @pytest.mark.asyncio
    async def test_llm_evaluate_error_returns_monitor(self):
        mock_llm = MagicMock()
        mock_chat = MagicMock()
        mock_completions = MagicMock()
        mock_completions.create = AsyncMock(side_effect=Exception("API error"))
        mock_llm.chat = mock_chat
        mock_llm.chat.completions = mock_completions
        agent = LiveIntelligenceAgent(mock_llm)
        result = await agent._llm_evaluate(None, deque(), {}, 1, 600, 3600, [])
        assert result == {"action": "monitor"}


class TestSurveyDesignerAgent:
    def test_validate_short_questions(self):
        from app.intelligence.agents.survey_designer import SurveyDesignerAgent
        from app.schemas.schemas import SurveyQuestion

        output = SurveyDesignerOutput(
            questions=[
                SurveyQuestion(id="q1", text="ok?", type="open_text"),
            ]
        )
        issues = SurveyDesignerAgent(MagicMock())._validate(output)
        assert "Too few questions" in " ".join(issues)

    def test_validate_concern_check(self):
        from app.intelligence.agents.survey_designer import SurveyDesignerAgent
        from app.schemas.schemas import SurveyQuestion

        output = SurveyDesignerOutput(
            questions=[SurveyQuestion(id=f"q{i}", text="ok?", type="open_text") for i in range(4)]
        )
        issues = SurveyDesignerAgent(MagicMock())._validate(output)
        assert any("concern" in i for i in issues)

    def test_validate_falsifiability_check(self):
        from app.intelligence.agents.survey_designer import SurveyDesignerAgent
        from app.schemas.schemas import SurveyQuestion

        output = SurveyDesignerOutput(
            questions=[SurveyQuestion(id=f"q{i}", text="ok?", type="open_text") for i in range(4)]
        )
        issues = SurveyDesignerAgent(MagicMock())._validate(output)
        assert any("falsifiability" in i for i in issues)

    def test_validate_confidence_check(self):
        from app.intelligence.agents.survey_designer import SurveyDesignerAgent
        from app.schemas.schemas import SurveyQuestion

        output = SurveyDesignerOutput(
            questions=[
                SurveyQuestion(
                    id=f"q{i}", text="ok?", type="scale_1_10", include_confidence_rating=False
                )
                for i in range(4)
            ]
        )
        issues = SurveyDesignerAgent(MagicMock())._validate(output)
        assert any("confidence" in i for i in issues)

    def test_validate_passes_good_survey(self):
        from app.intelligence.agents.survey_designer import SurveyDesignerAgent
        from app.schemas.schemas import SurveyQuestion

        output = SurveyDesignerOutput(
            questions=[
                SurveyQuestion(
                    id="q1",
                    text="How concerned are you?",
                    type="scale_1_10",
                    include_confidence_rating=True,
                ),
                SurveyQuestion(
                    id="q2",
                    text="Could you be wrong?",
                    type="scale_1_10",
                    include_confidence_rating=True,
                ),
                SurveyQuestion(
                    id="q3",
                    text="What's your opinion?",
                    type="multiple_choice",
                    options=["a", "b"],
                    include_confidence_rating=True,
                ),
                SurveyQuestion(id="q4", text="Any thoughts?", type="open_text"),
            ]
        )
        issues = SurveyDesignerAgent(MagicMock())._validate(output)
        assert issues == []

    @pytest.mark.asyncio
    async def test_generate_success(self):
        from app.intelligence.agents.survey_designer import SurveyDesignerAgent
        from app.schemas.schemas import SurveyQuestion

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(
            return_value=SurveyDesignerOutput(
                questions=[
                    SurveyQuestion(id="q1", text="How concerned?", type="open_text"),
                    SurveyQuestion(id="q2", text="What worries you?", type="open_text"),
                    SurveyQuestion(id="q3", text="Could you be wrong?", type="open_text"),
                    SurveyQuestion(
                        id="q4",
                        text="What's your take?",
                        type="scale_1_10",
                        include_confidence_rating=True,
                    ),
                ],
                design_rationale="test",
                watch_for=[],
            )
        )
        result = await SurveyDesignerAgent(mock_llm).generate("Test", "desc", [])
        assert isinstance(result, SurveyDesignerOutput)
        assert len(result.questions) == 4

    @pytest.mark.asyncio
    async def test_generate_retry_then_succeeds(self):
        from app.intelligence.agents.survey_designer import SurveyDesignerAgent
        from app.schemas.schemas import SurveyQuestion

        mock_llm = MagicMock()
        bad = SurveyDesignerOutput(
            questions=[SurveyQuestion(id="q1", text="only one?", type="open_text")],
            design_rationale="",
            watch_for=[],
        )
        good = SurveyDesignerOutput(
            questions=[
                SurveyQuestion(id="q1", text="How concerned?", type="open_text"),
                SurveyQuestion(id="q2", text="What worries you?", type="open_text"),
                SurveyQuestion(id="q3", text="Could you be wrong?", type="open_text"),
                SurveyQuestion(
                    id="q4",
                    text="What's your take?",
                    type="scale_1_10",
                    include_confidence_rating=True,
                ),
            ],
            design_rationale="test",
            watch_for=[],
        )
        mock_llm.messages.create = AsyncMock(side_effect=[bad, good])
        result = await SurveyDesignerAgent(mock_llm).generate("Test", "desc", [])
        assert len(result.questions) == 4

    @pytest.mark.asyncio
    async def test_generate_raises_after_all_retries(self):
        from app.intelligence.agents.survey_designer import SurveyDesignerAgent

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(side_effect=Exception("Persistent error"))
        with pytest.raises(Exception, match="Persistent error"):
            await SurveyDesignerAgent(mock_llm).generate("Test", "desc", [])


class TestTensionAnalystAgent:
    def test_sanitize_responses(self):
        from app.intelligence.agents.tension_analyst import TensionAnalystAgent

        responses = [
            {
                "respondent_hash": "abc123hash",
                "responses": [
                    {"question_id": "q1", "answer": "yes", "confidence": 8},
                ],
            }
        ]
        sanitized = TensionAnalystAgent(MagicMock())._sanitize_responses(responses)
        assert len(sanitized) == 1
        assert sanitized[0]["respondent"] == "abc123ha"
        assert sanitized[0]["answers"][0]["question_id"] == "q1"

    def test_sanitize_responses_strips_pii(self):
        from app.intelligence.agents.tension_analyst import TensionAnalystAgent

        responses = [
            {
                "respondent_hash": "abc123",
                "email": "user@example.com",
                "name": "John Doe",
                "responses": [{"question_id": "q1", "answer": "ok", "confidence": 5}],
            }
        ]
        sanitized = TensionAnalystAgent(MagicMock())._sanitize_responses(responses)
        assert "email" not in sanitized[0]
        assert "name" not in sanitized[0]

    @pytest.mark.asyncio
    async def test_generate_insufficient_responses(self):
        from app.intelligence.agents.tension_analyst import TensionAnalystAgent

        result, status = await TensionAnalystAgent(MagicMock()).generate({}, [], [], 0.2)
        assert result is None
        assert status == "insufficient_responses"

    @pytest.mark.asyncio
    async def test_generate_low_confidence(self):
        from app.intelligence.agents.tension_analyst import TensionAnalystAgent
        from app.schemas.schemas import TensionArea

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(
            return_value=TensionMapOutput(
                consensus_areas=[],
                tension_areas=[
                    TensionArea(
                        topic="budget",
                        tension_score=0.7,
                        summary="split",
                        perspective_a="spend",
                        perspective_b="save",
                        why_this_matters="important",
                        recommended_question="what do we do?",
                    )
                ],
                confidence=0.8,
            )
        )
        result, status = await TensionAnalystAgent(mock_llm).generate(
            {}, [], [{"respondent_hash": "a", "responses": []}], 0.4
        )
        assert status == "low_confidence"
        assert result.confidence == 0.4

    @pytest.mark.asyncio
    async def test_generate_ok(self):
        from app.intelligence.agents.tension_analyst import TensionAnalystAgent
        from app.schemas.schemas import TensionArea

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(
            return_value=TensionMapOutput(
                consensus_areas=[],
                tension_areas=[
                    TensionArea(
                        topic="budget",
                        tension_score=0.7,
                        summary="split",
                        perspective_a="spend",
                        perspective_b="save",
                        why_this_matters="important",
                        recommended_question="what do we do?",
                    )
                ],
                confidence=0.8,
            )
        )
        result, status = await TensionAnalystAgent(mock_llm).generate(
            {}, [], [{"respondent_hash": "a", "responses": []}], 0.6
        )
        assert status == "ok"
        assert result.confidence == 0.8

    @pytest.mark.asyncio
    async def test_generate_raises_on_error(self):
        from app.intelligence.agents.tension_analyst import TensionAnalystAgent

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(side_effect=Exception("API error"))
        with pytest.raises(Exception, match="API error"):
            await TensionAnalystAgent(mock_llm).generate(
                {}, [], [{"respondent_hash": "a", "responses": []}], 0.6
            )


class TestPostMortemGeneratorAgent:
    @pytest.mark.asyncio
    async def test_generate_success(self):
        from app.intelligence.agents.post_mortem_generator import (
            PostMortemDocument,
            PostMortemGeneratorAgent,
        )

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(
            return_value=PostMortemDocument(executive_summary="good meeting")
        )
        result = await PostMortemGeneratorAgent(mock_llm).generate(
            meeting_title="Retro",
            decisions=[],
            tension_map={},
            live_events=[],
            duration_minutes=30,
            survey_response_rate=0.8,
        )
        assert isinstance(result, PostMortemDocument)
        assert result.executive_summary == "good meeting"

    @pytest.mark.asyncio
    async def test_generate_raises_on_llm_error(self):
        from app.intelligence.agents.post_mortem_generator import PostMortemGeneratorAgent

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(side_effect=Exception("API error"))
        with pytest.raises(Exception, match="API error"):
            await PostMortemGeneratorAgent(mock_llm).generate(
                meeting_title="Retro",
                decisions=[],
                tension_map={},
                live_events=[],
                duration_minutes=30,
                survey_response_rate=0.8,
            )

    @pytest.mark.asyncio
    async def test_generate_with_instructor(self):
        from app.intelligence.agents.post_mortem_generator import (
            PostMortemDocument,
            PostMortemGeneratorAgent,
        )

        mock_llm = MagicMock()
        mock_llm.messages.create = AsyncMock(
            return_value=PostMortemDocument(executive_summary="good")
        )
        result = await PostMortemGeneratorAgent(mock_llm).generate(
            meeting_title="Retro",
            decisions=[],
            tension_map={},
            live_events=[],
            duration_minutes=30,
            survey_response_rate=0.5,
        )
        assert isinstance(result, PostMortemDocument)
        assert result.executive_summary == "good"


class TestMockAgent:
    @pytest.mark.asyncio
    async def test_survey_designer(self):
        result = await MockAgent("survey_designer").generate(
            meeting_title="Test", meeting_description="desc"
        )
        assert isinstance(result, SurveyDesignerOutput)

    @pytest.mark.asyncio
    async def test_tension_analyst_insufficient(self):
        result, status = await MockAgent("tension_analyst").generate(response_rate=0.2)
        assert result is None
        assert status == "insufficient_responses"

    @pytest.mark.asyncio
    async def test_tension_analyst_low_confidence(self):
        result, status = await MockAgent("tension_analyst").generate(
            responses=[{"respondent_hash": "a", "responses": []}],
            response_rate=0.4,
        )
        assert status == "low_confidence"
        assert result.confidence <= 0.40

    @pytest.mark.asyncio
    async def test_tension_analyst_ok(self):
        result, status = await MockAgent("tension_analyst").generate(
            responses=[{"respondent_hash": "a", "responses": []}],
            response_rate=0.6,
        )
        assert status == "ok"

    @pytest.mark.asyncio
    async def test_post_mortem_generator(self):
        result = await MockAgent("post_mortem_generator").generate(meeting_title="Test")
        assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_unknown_returns_none(self):
        result = await MockAgent("unknown").generate()
        assert result is None


class TestAgentFactory:
    def test_get_anthropic_client_no_key(self, monkeypatch):
        monkeypatch.setattr("app.intelligence.agents.factory.settings.ANTHROPIC_API_KEY", None)
        assert AgentFactory.get_anthropic_client() is None

    def test_get_survey_designer_no_key(self, monkeypatch):
        monkeypatch.setattr("app.intelligence.agents.factory.settings.ANTHROPIC_API_KEY", None)
        designer = AgentFactory.get_survey_designer()
        assert isinstance(designer, MockAgent)

    def test_get_tension_analyst_no_key(self, monkeypatch):
        monkeypatch.setattr("app.intelligence.agents.factory.settings.ANTHROPIC_API_KEY", None)
        analyst = AgentFactory.get_tension_analyst()
        assert isinstance(analyst, MockAgent)

    def test_get_post_mortem_no_key(self, monkeypatch):
        monkeypatch.setattr("app.intelligence.agents.factory.settings.ANTHROPIC_API_KEY", None)
        gen = AgentFactory.get_post_mortem_generator()
        assert isinstance(gen, MockAgent)
