import base64
import hashlib
import hmac
import json
import time


def base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


def base64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def encode_jwt(payload: dict, secret: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    b64_header = base64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    b64_payload = base64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))

    signature_input = f"{b64_header}.{b64_payload}".encode()
    signature = hmac.new(secret.encode("utf-8"), signature_input, hashlib.sha256).digest()
    b64_signature = base64url_encode(signature)

    return f"{b64_header}.{b64_payload}.{b64_signature}"


class JWTError(Exception):
    pass


def decode_jwt(token: str, secret: str) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise JWTError("Invalid token format")

    b64_header, b64_payload, b64_signature = parts

    # Verify signature
    signature_input = f"{b64_header}.{b64_payload}".encode()
    expected_signature = hmac.new(secret.encode("utf-8"), signature_input, hashlib.sha256).digest()
    expected_b64_signature = base64url_encode(expected_signature)

    # Constant time comparison for security
    if not hmac.compare_digest(b64_signature, expected_b64_signature):
        raise JWTError("Invalid signature")

    try:
        payload = json.loads(base64url_decode(b64_payload).decode("utf-8"))
        exp = payload.get("exp")
        if exp is not None and float(exp) < time.time():
            raise JWTError("Token expired")
        return payload
    except JWTError:
        raise
    except Exception as e:
        raise JWTError("Invalid payload") from e
