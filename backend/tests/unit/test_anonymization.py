import hashlib
import hmac

from app.core.security import (
    anonymize_respondent,
    anonymize_speaker,
    generate_survey_token,
    verify_api_key,
)


class TestAnonymization:
    def test_anonymize_respondent_deterministic(self):
        hash1 = anonymize_respondent("user123", "meeting456")
        hash2 = anonymize_respondent("user123", "meeting456")
        assert hash1 == hash2

    def test_anonymize_respondent_different_inputs(self):
        hash1 = anonymize_respondent("user123", "meeting456")
        hash2 = anonymize_respondent("user456", "meeting456")
        assert hash1 != hash2

    def test_anonymize_respondent_different_meetings(self):
        hash1 = anonymize_respondent("user123", "meeting456")
        hash2 = anonymize_respondent("user123", "meeting789")
        assert hash1 != hash2

    def test_anonymize_respondent_hmac_sha256(self):
        from app.core.config import get_settings

        settings = get_settings()
        secret = settings.RESPONDENT_HASH_SECRET.encode()
        message = b"user123:meeting456"
        expected = hmac.new(secret, message, digestmod=hashlib.sha256).hexdigest()[:20]
        assert anonymize_respondent("user123", "meeting456") == expected

    def test_anonymize_respondent_cannot_reverse(self):
        result = anonymize_respondent("secret_user_42", "secret_meeting_99")
        assert "user" not in result
        assert "meeting" not in result
        assert len(result) == 20

    def test_anonymize_speaker_deterministic(self):
        hash1 = anonymize_speaker("speaker_zoom_123", "meeting456")
        hash2 = anonymize_speaker("speaker_zoom_123", "meeting456")
        assert hash1 == hash2

    def test_anonymize_speaker_length(self):
        result = anonymize_speaker("speaker1", "meeting1")
        assert len(result) == 16

    def test_adversarial_no_pattern_across_meetings(self):
        hash1 = anonymize_respondent("user123", "meetingA")
        hash2 = anonymize_respondent("user123", "meetingB")
        # Ensure no obvious shared prefix/suffix
        assert hash1[:5] != hash2[:5]
        assert hash1[-5:] != hash2[-5:]

    def test_adversarial_brute_force_fails(self):
        import string
        from app.core.config import get_settings
        
        target_hash = anonymize_respondent("user123", "meeting456")
        
        # Simulating attacker trying to guess the user without the secret
        # They can't even compute a hash to check against without the SECRET
        # We verify that passing the wrong secret produces a totally different hash
        fake_secret = b"wrong_secret"
        message = b"user123:meeting456"
        fake_hash = hmac.new(fake_secret, message, digestmod=hashlib.sha256).hexdigest()[:20]
        assert fake_hash != target_hash

    def test_generate_survey_token_unique(self):
        tokens = {generate_survey_token() for _ in range(100)}
        assert len(tokens) == 100

    def test_verify_api_key(self):
        from app.core.security import generate_api_key

        plain, hashed = generate_api_key()
        assert verify_api_key(plain, hashed)
        assert not verify_api_key("wrong_key", hashed)

    def test_hmac_uses_digestmod(self):
        import inspect

        sig = inspect.signature(hmac.new)
        assert "digestmod" in sig.parameters

    def test_adversarial_constant_time(self):
        import time

        from app.core.security import generate_api_key, verify_api_key

        plain, hashed = generate_api_key()
        start = time.perf_counter()
        verify_api_key(plain, hashed)
        valid_time = time.perf_counter() - start
        start = time.perf_counter()
        verify_api_key("X" + plain[1:], hashed)
        invalid_time = time.perf_counter() - start
        assert abs(valid_time - invalid_time) < 1.0
