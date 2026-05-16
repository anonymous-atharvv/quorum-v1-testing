import time

import pytest

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    InsufficientResponsesError,
    NotFoundError,
    QuorumException,
    RateLimitError,
    ValidationError,
)
from app.core.jwt_utils import JWTError, decode_jwt, encode_jwt


class TestJWTUtils:
    def test_encode_decode(self):
        secret = "my-secret-key"
        payload = {"sub": "user123", "org_id": "org456", "email": "test@test.com"}
        token = encode_jwt(payload, secret)
        decoded = decode_jwt(token, secret)
        assert decoded["sub"] == "user123"
        assert decoded["org_id"] == "org456"
        assert decoded["email"] == "test@test.com"

    def test_decode_invalid_format(self):
        with pytest.raises(JWTError, match="Invalid token format"):
            decode_jwt("bad-token", "secret")

    def test_decode_invalid_signature(self):
        secret1 = "secret1"
        secret2 = "secret2"
        payload = {"sub": "user123"}
        token = encode_jwt(payload, secret1)
        with pytest.raises(JWTError, match="Invalid signature"):
            decode_jwt(token, secret2)

    def test_decode_expired_token(self):
        secret = "my-secret"
        payload = {"sub": "user123", "exp": str(time.time() - 100)}
        token = encode_jwt(payload, secret)
        with pytest.raises(JWTError, match="Token expired"):
            decode_jwt(token, secret)

    def test_decode_invalid_payload(self):
        secret = "my-secret"
        import json

        from app.core.jwt_utils import base64url_encode

        header = {"alg": "HS256", "typ": "JWT"}
        b64_header = base64url_encode(json.dumps(header, separators=(",", ":")).encode())
        bad_payload_b64 = base64url_encode(b"not json")
        signature_input = f"{b64_header}.{bad_payload_b64}".encode()
        import hashlib
        import hmac

        sig = base64url_encode(hmac.new(secret.encode(), signature_input, hashlib.sha256).digest())
        bad_token = f"{b64_header}.{bad_payload_b64}.{sig}"
        with pytest.raises(JWTError, match="Invalid payload"):
            decode_jwt(bad_token, secret)

    def test_round_trip_with_extra_fields(self):
        secret = "secret123"
        payload = {
            "sub": "u1",
            "org_id": "o1",
            "email": "a@b.com",
            "role": "admin",
            "exp": str(time.time() + 3600),
        }
        token = encode_jwt(payload, secret)
        decoded = decode_jwt(token, secret)
        assert decoded["role"] == "admin"
        assert "exp" in decoded

    def test_decode_no_expiry(self):
        secret = "key"
        payload = {"sub": "user123", "org_id": "o1"}
        token = encode_jwt(payload, secret)
        decoded = decode_jwt(token, secret)
        assert decoded["sub"] == "user123"


class TestExceptions:
    def test_quorum_exception(self):
        exc = QuorumException(
            code="TEST", message="test error", status_code=400, details={"foo": "bar"}
        )
        assert exc.status_code == 400
        assert exc.detail == {
            "error": {"code": "TEST", "message": "test error", "details": {"foo": "bar"}}
        }

    def test_not_found_error(self):
        exc = NotFoundError(resource="meeting", resource_id="123")
        assert exc.status_code == 404
        assert "MEETING_NOT_FOUND" in exc.detail["error"]["code"]
        assert "123" in exc.detail["error"]["message"]

    def test_forbidden_error(self):
        exc = ForbiddenError("Not allowed")
        assert exc.status_code == 403
        assert exc.detail["error"]["code"] == "FORBIDDEN"
        assert exc.detail["error"]["message"] == "Not allowed"

    def test_forbidden_error_default_message(self):
        exc = ForbiddenError()
        assert exc.status_code == 403

    def test_conflict_error(self):
        exc = ConflictError("Resource exists")
        assert exc.status_code == 409
        assert exc.detail["error"]["code"] == "CONFLICT"

    def test_validation_error(self):
        exc = ValidationError("Invalid input", details={"field": "email"})
        assert exc.status_code == 422
        assert exc.detail["error"]["code"] == "VALIDATION_ERROR"
        assert exc.detail["error"]["details"] == {"field": "email"}

    def test_validation_error_no_details(self):
        exc = ValidationError("Invalid")
        assert exc.detail["error"]["details"] == {}

    def test_rate_limit_error(self):
        exc = RateLimitError()
        assert exc.status_code == 429
        assert exc.detail["error"]["code"] == "RATE_LIMIT_EXCEEDED"

    def test_insufficient_responses_error(self):
        exc = InsufficientResponsesError(0.25)
        assert exc.status_code == 422
        assert exc.detail["error"]["code"] == "INSUFFICIENT_RESPONSES"
        assert exc.detail["error"]["details"]["response_rate"] == 0.25
