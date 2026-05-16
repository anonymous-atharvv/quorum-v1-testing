from app.core.config import Settings, get_settings, normalize_database_url


class TestSettings:
    def test_get_settings_returns_singleton(self):
        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2

    def test_auth0_issuer(self):
        settings = get_settings()
        assert settings.AUTH0_ISSUER == f"https://{settings.AUTH0_DOMAIN}/"

    def test_auth0_jwks_url(self):
        settings = get_settings()
        assert settings.AUTH0_JWKS_URL == f"https://{settings.AUTH0_DOMAIN}/.well-known/jwks.json"

    def test_is_development(self):
        settings = get_settings()
        assert settings.is_development is True

    def test_is_production(self):
        settings = get_settings()
        assert settings.is_production is False

    def test_normalized_database_url_sqlite(self):
        url = normalize_database_url("sqlite+aiosqlite:///./test.db")
        assert url == "sqlite+aiosqlite:///./test.db"

    def test_normalized_database_url_postgres(self):
        url = normalize_database_url("postgres://user:pass@localhost/db")
        assert url == "postgresql+asyncpg://user:pass@localhost/db"

    def test_normalized_database_url_postgresql_asyncpg(self):
        url = normalize_database_url("postgresql+asyncpg://user:pass@localhost/db")
        assert url == "postgresql+asyncpg://user:pass@localhost/db"

    def test_cors_origins_list(self):
        settings = get_settings()
        assert isinstance(settings.CORS_ORIGINS, list)

    def test_cors_origins_parsed_from_string(self):
        s = Settings(CORS_ORIGINS="http://a.com, http://b.com")
        assert s.CORS_ORIGINS == ["http://a.com", "http://b.com"]

    def test_cors_origins_parsed_json(self):
        s = Settings(CORS_ORIGINS='["http://a.com"]')
        assert s.CORS_ORIGINS == ["http://a.com"]

    def test_parse_cors_valid_json(self):
        s = Settings.model_config
        assert s is not None

    def test_cors_origins_invalid_json_bracket(self):
        s = Settings(CORS_ORIGINS="[invalid")
        assert isinstance(s.CORS_ORIGINS, list)

    def test_cors_origins_empty_string_returns_list(self):
        s = Settings(CORS_ORIGINS="")
        assert s.CORS_ORIGINS == []

    def test_normalized_database_url_postgres_with_sslmode(self):
        url = normalize_database_url("postgresql+asyncpg://user:pass@localhost/db?sslmode=require")
        assert "sslmode" not in url
        assert "ssl=require" in url

    def test_normalized_database_url_postgres_sslmode_non_require(self):
        url = normalize_database_url("postgresql+asyncpg://user:pass@localhost/db?sslmode=disable")
        assert "sslmode" not in url
        assert "ssl=disable" in url

    def test_parse_cors_non_string(self):
        s = Settings(CORS_ORIGINS=["http://a.com"])
        assert s.CORS_ORIGINS == ["http://a.com"]


class TestDatabase:
    def test_base_imports(self):
        from app.core.database import Base, async_session_factory, engine, get_db

        assert Base is not None
        assert engine is not None
        assert async_session_factory is not None
        assert get_db is not None

    def test_set_rls_org_id_sqlite_returns_early(self):
        import asyncio

        from app.core.database import set_rls_org_id

        result = asyncio.run(set_rls_org_id(None, "test"))
        assert result is None
