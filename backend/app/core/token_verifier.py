import asyncio
import time
from collections.abc import Mapping
from typing import Any

import httpx

try:
    from jose import JWTError as JoseJWTError
    from jose import jwt as jose_jwt
except ModuleNotFoundError:
    JoseJWTError = Exception
    jose_jwt = None

from app.core.config import get_settings

settings = get_settings()

_JWKS_TTL_SECONDS = 300
_jwks_cache: dict[str, dict[str, Any]] = {}
_jwks_cache_updated_at = 0.0
_jwks_lock = asyncio.Lock()
_jwks_client: httpx.AsyncClient | None = None


class TokenValidationError(Exception):
    pass


def _get_jwks_client() -> httpx.AsyncClient:
    global _jwks_client
    if _jwks_client is None:
        _jwks_client = httpx.AsyncClient(timeout=5.0)
    return _jwks_client


async def _fetch_jwks() -> dict[str, dict[str, Any]]:
    global _jwks_cache, _jwks_cache_updated_at
    now = time.time()
    if _jwks_cache and (now - _jwks_cache_updated_at) < _JWKS_TTL_SECONDS:
        return _jwks_cache

    async with _jwks_lock:
        now = time.time()
        if _jwks_cache and (now - _jwks_cache_updated_at) < _JWKS_TTL_SECONDS:
            return _jwks_cache

        try:
            client = _get_jwks_client()
            response = await client.get(settings.AUTH0_JWKS_URL)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPStatusError, httpx.RequestError):
            if _jwks_cache:
                logger = __import__("logging").getLogger(__name__)
                logger.warning("JWKS fetch failed, serving stale cache")
                return _jwks_cache
            raise TokenValidationError("Unable to fetch Auth0 JWKS")

        keys = payload.get("keys", [])
        if not isinstance(keys, list):
            raise TokenValidationError("Invalid Auth0 JWKS response format")

        mapped: dict[str, dict[str, Any]] = {}
        for key in keys:
            kid = key.get("kid")
            if isinstance(kid, str) and kid:
                mapped[kid] = key

        if not mapped:
            raise TokenValidationError("No usable keys in Auth0 JWKS")

        _jwks_cache = mapped
        _jwks_cache_updated_at = now
        return _jwks_cache


def _decode_dev_jwt(token: str) -> Mapping[str, Any]:
    from app.core.jwt_utils import JWTError as LocalJWTError
    from app.core.jwt_utils import decode_jwt

    try:
        return decode_jwt(token, settings.SECRET_KEY)
    except LocalJWTError as exc:
        raise TokenValidationError("Invalid development authentication token") from exc


async def verify_access_token(token: str) -> Mapping[str, Any]:
    if not jose_jwt:
        raise TokenValidationError(
            "Token verifier dependency is missing (python-jose not installed)"
        )

    header: dict[str, Any]
    try:
        header = jose_jwt.get_unverified_header(token)
    except JoseJWTError as exc:
        raise TokenValidationError("Invalid token header") from exc

    alg = header.get("alg")

    # Auth0 RS256 flow
    if alg == "RS256":
        kid = header.get("kid")
        if not isinstance(kid, str) or not kid:
            raise TokenValidationError("Missing key id in Auth0 token")
        jwks = await _fetch_jwks()
        jwk = jwks.get(kid)
        if not jwk:
            raise TokenValidationError("Unknown Auth0 signing key")

        try:
            return jose_jwt.decode(
                token,
                jwk,
                algorithms=["RS256"],
                audience=settings.AUTH0_AUDIENCE,
                issuer=settings.AUTH0_ISSUER,
            )
        except JoseJWTError as exc:
            raise TokenValidationError("Invalid Auth0 access token") from exc

    # Dev HS256 fallback (only in non-production)
    if settings.is_production:
        raise TokenValidationError("Only RS256 tokens accepted in production")

    if alg == "HS256":
        return _decode_dev_jwt(token)

    raise TokenValidationError(f"Unsupported token algorithm: {alg}")
