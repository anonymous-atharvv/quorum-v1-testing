from collections import deque

from app.intelligence.agents.live_agent import detect_hippo, groupthink_precheck


class TestHippoDetection:
    def test_no_alert_before_5_minutes(self):
        result = detect_hippo({"a": 100}, 200, 240, 0)
        assert result is None

    def test_no_alert_when_balanced(self):
        result = detect_hippo({"a": 100, "b": 90, "c": 80}, 270, 400, 0)
        assert result is None

    def test_medium_alert_at_38_percent(self):
        result = detect_hippo({"a": 115, "b": 110, "c": 75}, 300, 400, 0)
        assert result is not None
        assert result.urgency == "medium"

    def test_high_alert_at_45_percent(self):
        result = detect_hippo({"a": 230, "b": 70, "c": 50}, 350, 400, 0)
        assert result is not None
        assert result.urgency == "high"

    def test_no_alert_after_2_alerts(self):
        result = detect_hippo({"a": 400, "b": 100}, 500, 400, 2)
        assert result is None

    def test_capped_at_2_alerts(self):
        r1 = detect_hippo({"a": 400, "b": 100}, 500, 400, 0)
        assert r1 is not None
        r2 = detect_hippo({"a": 400, "b": 100}, 500, 400, 2)
        assert r2 is None

    def test_no_zero_division(self):
        result = detect_hippo({}, 0, 400, 0)
        assert result is None


class TestGroupthinkPrecheck:
    def test_no_check_before_8_minutes(self):
        buf = deque([{"text": "i agree"}], maxlen=200)
        assert groupthink_precheck(buf, [{"tension_score": 0.8}], 400) is False

    def test_no_trigger_without_tension(self):
        buf = deque([{"text": "i agree"}], maxlen=200)
        assert groupthink_precheck(buf, [], 500) is False

    def test_no_trigger_low_tension_score(self):
        buf = deque([{"text": "i agree"}], maxlen=200)
        assert groupthink_precheck(buf, [{"tension_score": 0.2}], 500) is False

    def test_trigger_with_consensus_signals(self):
        buf = deque(
            [
                {"text": s}
                for s in [
                    "i agree with that approach",
                    "that makes sense to me",
                    "exactly what I was thinking",
                    "sounds good",
                ]
            ],
            maxlen=200,
        )
        assert groupthink_precheck(buf, [{"tension_score": 0.8}], 500) is True

    def test_no_trigger_few_consensus_signals(self):
        buf = deque([{"text": "i agree"}], maxlen=200)
        assert groupthink_precheck(buf, [{"tension_score": 0.8}], 500) is False

    def test_detects_consensus_in_recent_buffer(self):
        buf = deque(
            [{"text": "random text"}] * 10
            + [{"text": "i agree"}, {"text": "exactly"}, {"text": "sounds good"}],
            maxlen=200,
        )
        assert groupthink_precheck(buf, [{"tension_score": 0.8}], 500) is True
