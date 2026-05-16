import hashlib
import hmac
import secrets
from datetime import UTC, datetime

from app.core.config import get_settings

settings = get_settings()


def anonymize_respondent(user_id: str, meeting_id: str) -> str:
    secret = settings.RESPONDENT_HASH_SECRET.encode()
    message = f"{user_id}:{meeting_id}".encode()
    return hmac.new(secret, message, digestmod=hashlib.sha256).hexdigest()[:20]


def anonymize_speaker(speaker_platform_id: str, meeting_id: str) -> str:
    secret = settings.SPEAKER_HASH_SECRET.encode()
    message = f"{speaker_platform_id}:{meeting_id}".encode()
    return hmac.new(secret, message, digestmod=hashlib.sha256).hexdigest()[:16]


def generate_survey_token() -> str:
    return secrets.token_urlsafe(32)


def generate_api_key() -> tuple[str, str]:
    plain_key = f"qm_live_{secrets.token_urlsafe(32)}"
    key_hash = hashlib.sha256(plain_key.encode()).hexdigest()
    return plain_key, key_hash


def verify_api_key(plain_key: str, stored_hash: str) -> bool:
    return hashlib.sha256(plain_key.encode()).hexdigest() == stored_hash


def utc_now() -> datetime:
    return datetime.now(UTC)
