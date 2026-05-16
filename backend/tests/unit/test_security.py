"""Tests for security utilities — anonymization, tokens, hashing."""

from app.core.security import (
    anonymize_respondent,
    anonymize_speaker,
    generate_api_key,
    generate_survey_token,
    verify_api_key,
)


class TestAnonymization:
    def test_anonymize_respondent_is_deterministic(self):
        h1 = anonymize_respondent("user-1", "meeting-1")
        h2 = anonymize_respondent("user-1", "meeting-1")
        assert h1 == h2

    def test_anonymize_respondent_is_meeting_scoped(self):
        h1 = anonymize_respondent("user-1", "meeting-1")
        h2 = anonymize_respondent("user-1", "meeting-2")
        assert h1 != h2

    def test_anonymize_respondent_has_correct_length(self):
        h = anonymize_respondent("user-1", "meeting-1")
        assert len(h) == 20

    def test_anonymize_speaker_is_meeting_scoped(self):
        h1 = anonymize_speaker("speaker-1", "meeting-1")
        h2 = anonymize_speaker("speaker-1", "meeting-2")
        assert h1 != h2

    def test_anonymize_speaker_has_correct_length(self):
        h = anonymize_speaker("speaker-1", "meeting-1")
        assert len(h) == 16


class TestTokens:
    def test_generate_survey_token_is_unique(self):
        t1 = generate_survey_token()
        t2 = generate_survey_token()
        assert t1 != t2
        assert len(t1) > 20

    def test_generate_api_key_returns_pair(self):
        plain, hashed = generate_api_key()
        assert plain.startswith("qm_live_")
        assert verify_api_key(plain, hashed)
        assert not verify_api_key("wrong_key", hashed)
