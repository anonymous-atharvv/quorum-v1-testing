import json
import logging
from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_ENV: Literal["development", "staging", "production"] = "development"
    SECRET_KEY: str = "dev-secret-change-me-in-production"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]
    CORS_ALLOW_CREDENTIALS: bool = True

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors(cls, v: str | list) -> list[str]:
        if isinstance(v, str):
            raw = v.strip()
            if not raw:
                logger.warning("CORS_ORIGINS is empty — all cross-origin requests will be blocked")
                return []
            if raw.startswith("["):
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, list):
                        result = [str(o).strip().rstrip("/") for o in parsed if str(o).strip()]
                        if not result:
                            logger.warning("CORS_ORIGINS parsed to empty list — all cross-origin requests will be blocked")
                        return result
                except json.JSONDecodeError:
                    pass
            result = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
            if not result:
                logger.warning("CORS_ORIGINS parsed to empty list — all cross-origin requests will be blocked")
            return result
        if isinstance(v, list):
            result = [str(o).strip().rstrip("/") for o in v if str(o).strip()]
            return result
        return []

    AUTH0_DOMAIN: str = "quorum-dev.auth0.com"
    AUTH0_CLIENT_ID: str = ""
    AUTH0_CLIENT_SECRET: str = ""
    AUTH0_AUDIENCE: str = "https://api.quorum.ai"
    AUTH0_ALGORITHMS: list[str] = ["RS256"]

    @property
    def AUTH0_ISSUER(self) -> str:
        return f"https://{self.AUTH0_DOMAIN}/"

    @property
    def AUTH0_JWKS_URL(self) -> str:
        return f"https://{self.AUTH0_DOMAIN}/.well-known/jwks.json"

    DATABASE_URL: str = "sqlite+aiosqlite:///./quorum.db"
    DATABASE_ECHO: bool = False
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10

    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_REQUIRED: bool = False

    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"
    OPENAI_API_KEY: str = ""
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-large"
    DEEPGRAM_API_KEY: str = ""

    PINECONE_API_KEY: str = ""
    PINECONE_INDEX: str = "quorum-decisions"

    RESPONDENT_HASH_SECRET: str = "dev-respondent-secret-change-me"
    SPEAKER_HASH_SECRET: str = "dev-speaker-secret-change-me"

    SENDGRID_API_KEY: str = ""
    SENDGRID_FROM_EMAIL: str = "hello@quorum.ai"
    SENDGRID_FROM_NAME: str = "Quorum"

    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    S3_BUCKET: str = "quorum-recordings"

    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    RATE_LIMIT_STARTER: int = 100
    RATE_LIMIT_GROWTH: int = 500
    RATE_LIMIT_ENTERPRISE: int = 2000

    ZOOM_CLIENT_ID: str = ""
    ZOOM_CLIENT_SECRET: str = ""
    ZOOM_WEBHOOK_SECRET: str = ""

    SENTRY_DSN: str = ""

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def is_development(self) -> bool:
        return self.APP_ENV == "development"

    @property
    def normalized_database_url(self) -> str:
        return normalize_database_url(self.DATABASE_URL)


def normalize_database_url(url: str) -> str:
    """Normalize DB URLs for SQLAlchemy async engine (Railway/Postgres friendly)."""
    db_url = url.strip()
    if db_url.startswith("postgres://"):
        db_url = "postgresql://" + db_url[len("postgres://") :]
    if db_url.startswith("postgresql://") and "+asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

    # Railway/libpq often provides sslmode=require. asyncpg expects ssl=require.
    if "postgresql+asyncpg://" in db_url and "sslmode=" in db_url:
        parts = urlsplit(db_url)
        qs = dict(parse_qsl(parts.query, keep_blank_values=True))
        sslmode = qs.pop("sslmode", None)
        if sslmode and "ssl" not in qs:
            qs["ssl"] = "require" if sslmode == "require" else sslmode
        db_url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(qs), parts.fragment))

    return db_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
