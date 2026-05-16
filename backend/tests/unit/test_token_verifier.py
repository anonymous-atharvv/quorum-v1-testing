import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.token_verifier import (
    TokenValidationError,
    _decode_dev_jwt,
    _fetch_jwks,
    _jwks_cache,
    verify_access_token,
)


class TestTokenVerifier:
    def teardown_method(self):
        _jwks_cache.clear()
        global _jwks_cache_updated_at
        _jwks_cache_updated_at = 0.0

    @patch("app.core.token_verifier.jose_jwt", None)
    @pytest.mark.asyncio
    async def test_verify_no_jose(self):
        with pytest.raises(TokenValidationError, match="not installed"):
            await verify_access_token("test")

    @patch("app.core.token_verifier.jose_jwt")
    @pytest.mark.asyncio
    async def test_verify_invalid_header(self, mock_jose):
        from jose import JWTError as JoseJWTError

        mock_jose.get_unverified_header.side_effect = JoseJWTError("bad header")
        with pytest.raises(TokenValidationError, match="Invalid token header"):
            await verify_access_token("test")

    @patch("app.core.token_verifier.jose_jwt")
    @pytest.mark.asyncio
    async def test_verify_dev_hs256_success(self, mock_jose):
        mock_jose.get_unverified_header.return_value = {"alg": "HS256", "kid": "dev"}
        mock_decode = MagicMock(return_value={"sub": "user123"})
        with patch("app.core.token_verifier._decode_dev_jwt", mock_decode):
            result = await verify_access_token("test_token")
            assert result["sub"] == "user123"

    @patch("app.core.token_verifier.jose_jwt")
    @patch("app.core.token_verifier.settings")
    @pytest.mark.asyncio
    async def test_verify_production_rejects_hs256(self, mock_settings, mock_jose):
        mock_jose.get_unverified_header.return_value = {"alg": "HS256"}
        mock_settings.is_production = True
        with pytest.raises(TokenValidationError, match="production"):
            await verify_access_token("test")

    @patch("app.core.token_verifier.jose_jwt")
    @pytest.mark.asyncio
    async def test_verify_unsupported_alg(self, mock_jose):
        mock_jose.get_unverified_header.return_value = {"alg": "ED25519"}
        with pytest.raises(TokenValidationError, match="Unsupported"):
            await verify_access_token("test")

    @patch("app.core.token_verifier.jose_jwt")
    @patch("app.core.token_verifier.settings")
    @pytest.mark.asyncio
    async def test_verify_rs256_missing_kid(self, mock_settings, mock_jose):
        mock_jose.get_unverified_header.return_value = {"alg": "RS256"}
        with pytest.raises(TokenValidationError, match="Missing key id"):
            await verify_access_token("test")

    @patch("app.core.token_verifier.jose_jwt")
    @patch("app.core.token_verifier.settings")
    @pytest.mark.asyncio
    async def test_verify_rs256_unknown_key(self, mock_settings, mock_jose):
        mock_jose.get_unverified_header.return_value = {"alg": "RS256", "kid": "unknown"}
        with patch("app.core.token_verifier._fetch_jwks", AsyncMock(return_value={})):
            with pytest.raises(TokenValidationError, match="Unknown Auth0"):
                await verify_access_token("test")

    @patch("app.core.token_verifier.jose_jwt")
    @patch("app.core.token_verifier.settings")
    @pytest.mark.asyncio
    async def test_verify_rs256_success(self, mock_settings, mock_jose):
        mock_jose.get_unverified_header.return_value = {"alg": "RS256", "kid": "key1"}
        mock_jose.decode.return_value = {"sub": "auth0|123"}
        with patch(
            "app.core.token_verifier._fetch_jwks", AsyncMock(return_value={"key1": {"kty": "RSA"}})
        ):
            result = await verify_access_token("test")
            assert result["sub"] == "auth0|123"

    @patch("app.core.token_verifier.jose_jwt")
    @pytest.mark.asyncio
    async def test_verify_rs256_decode_error(self, mock_jose):
        from jose import JWTError as JoseJWTError

        mock_jose.get_unverified_header.return_value = {"alg": "RS256", "kid": "key1"}
        mock_jose.decode.side_effect = JoseJWTError("bad signature")
        with patch(
            "app.core.token_verifier._fetch_jwks", AsyncMock(return_value={"key1": {"kty": "RSA"}})
        ):
            with pytest.raises(TokenValidationError, match="Invalid Auth0"):
                await verify_access_token("test")


class TestFetchJWKS:
    def teardown_method(self):
        _jwks_cache.clear()
        global _jwks_cache_updated_at
        _jwks_cache_updated_at = 0.0

    @pytest.mark.asyncio
    async def test_fetch_jwks_uses_cache(self):
        import app.core.token_verifier as tv

        tv._jwks_cache["cached_key"] = {"kty": "RSA"}
        tv._jwks_cache_updated_at = time.time()
        result = await _fetch_jwks()
        assert "cached_key" in result

    @pytest.mark.asyncio
    async def test_fetch_jwks_error(self):
        with patch("httpx.AsyncClient") as mock_client:
            mock_instance = MagicMock()
            mock_instance.__aenter__.return_value.get = AsyncMock(
                side_effect=Exception("network error")
            )
            mock_client.return_value = mock_instance
            with pytest.raises(TokenValidationError, match="Unable to fetch"):
                await _fetch_jwks()

    @pytest.mark.asyncio
    async def test_fetch_jwks_no_keys(self):
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json = MagicMock(return_value={"keys": []})
            mock_instance = MagicMock()
            mock_instance.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            mock_client.return_value = mock_instance
            with pytest.raises(TokenValidationError, match="No usable keys"):
                await _fetch_jwks()

    @pytest.mark.asyncio
    async def test_fetch_jwks_invalid_format(self):
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json = MagicMock(return_value={"keys": "not_a_list"})
            mock_instance = MagicMock()
            mock_instance.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            mock_client.return_value = mock_instance
            with pytest.raises(TokenValidationError, match="Invalid Auth0 JWKS"):
                await _fetch_jwks()

    @pytest.mark.asyncio
    async def test_fetch_jwks_success(self):
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json = MagicMock(return_value={"keys": [{"kid": "key1", "kty": "RSA"}]})
            mock_instance = MagicMock()
            mock_instance.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            mock_client.return_value = mock_instance
            result = await _fetch_jwks()
            assert "key1" in result
            assert result["key1"]["kty"] == "RSA"


class TestDecodeDevJWT:
    def test_decode_dev_jwt_success(self):
        from app.core.config import get_settings
        from app.core.jwt_utils import encode_jwt

        settings = get_settings()
        payload = {"sub": "test_user", "type": "dev_access"}
        token = encode_jwt(payload, settings.SECRET_KEY)
        result = _decode_dev_jwt(token)
        assert result["sub"] == "test_user"

    def test_decode_dev_jwt_invalid_token(self):
        with pytest.raises(TokenValidationError):
            _decode_dev_jwt("not.a.token")

    def test_decode_dev_jwt_expired(self):
        from app.core.config import get_settings
        from app.core.jwt_utils import encode_jwt

        settings = get_settings()
        import time

        payload = {"sub": "test", "exp": int(time.time()) - 3600}
        token = encode_jwt(payload, settings.SECRET_KEY)
        with pytest.raises(TokenValidationError):
            _decode_dev_jwt(token)
