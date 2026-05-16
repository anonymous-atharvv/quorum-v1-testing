import asyncio
import logging
import uuid
from contextlib import asynccontextmanager
from time import time

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.routers import (
    auth,
    decisions,
    gdpr,
    intelligence,
    meetings,
    notifications,
    orgs,
    outcomes,
    prompts,
    sessions,
    surveys,
    webhooks,
)
from app.core.config import get_settings

settings = get_settings()

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer()
        if settings.is_development
        else structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)
logging.basicConfig(
    format="%(message)s", level=logging.DEBUG if settings.is_development else logging.INFO
)
logger = structlog.get_logger("quorum")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.SENTRY_DSN:
        import sentry_sdk

        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.APP_ENV,
            traces_sample_rate=0.1,
            profiles_sample_rate=0.05,
        )
        logger.info("sentry initialized", dsn=settings.SENTRY_DSN[:20])
    logger.info("quorum api starting", env=settings.APP_ENV)
    yield
    logger.info("quorum api shutting down")


app = FastAPI(
    title="Quorum — Collective Intelligence Platform",
    description="Makes organizational group decisions measurably better",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
)

from fastapi.middleware.gzip import GZipMiddleware

allow_credentials = settings.CORS_ALLOW_CREDENTIALS
if "*" in settings.CORS_ORIGINS and allow_credentials:
    logger.warning("cors_allow_credentials disabled because origins contains '*'")
    allow_credentials = False

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        csp = (
            "default-src 'self'; "
            "img-src 'self' data: https:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "connect-src 'self' ws: wss: http: https:; "
            "frame-ancestors 'none';"
        )
        response.headers["Content-Security-Policy"] = csp
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    _buckets: dict[str, list[float]] = {}
    _lock = asyncio.Lock()

    @classmethod
    def reset_buckets(cls):
        cls._buckets.clear()

    def __init__(self, app, requests_per_min: dict[str, int] | None = None):
        super().__init__(app)
        self._requests_per_min = requests_per_min or {
            "starter": settings.RATE_LIMIT_STARTER,
            "growth": settings.RATE_LIMIT_GROWTH,
            "enterprise": settings.RATE_LIMIT_ENTERPRISE,
        }
        self._cleanup_counter = 0

    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith(("/health", "/api/v1/webhooks")):
            return await call_next(request)

        plan = request.headers.get("X-Org-Plan", "starter")
        limit = self._requests_per_min.get(plan, self._requests_per_min["starter"])
        key = f"{plan}:{request.client.host if request.client else 'unknown'}"

        now = time()

        async with self._lock:
            bucket = self._buckets.setdefault(key, [])
            bucket[:] = [ts for ts in bucket if now - ts < 60]
            if len(bucket) >= limit:
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": {
                            "code": "RATE_LIMIT_EXCEEDED",
                            "message": "Too many requests. Please try again later.",
                            "details": {},
                        }
                    },
                    headers={"Retry-After": "60"},
                )
            bucket.append(now)

            self._cleanup_counter = (self._cleanup_counter + 1) % 100
            if self._cleanup_counter == 0:
                cutoff = now - 120
                stale = [k for k, v in self._buckets.items() if not v or v[-1] < cutoff]
                for k in stale:
                    del self._buckets[k]

        return await call_next(request)


app.add_middleware(RequestIDMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    req_id = request.headers.get("X-Request-ID", "")
    logger.error("unhandled exception", exc_info=exc, path=str(request.url), req_id=req_id)
    if settings.SENTRY_DSN:
        import sentry_sdk

        sentry_sdk.capture_exception(exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "req_id": req_id,
            }
        },
    )


# ── Routers ────────────────────────────────────
v1_prefix = settings.API_V1_PREFIX

app.include_router(auth.router, prefix=v1_prefix)
app.include_router(orgs.router, prefix=v1_prefix)
app.include_router(meetings.router, prefix=v1_prefix)
app.include_router(surveys.router, prefix=v1_prefix)
app.include_router(decisions.router, prefix=v1_prefix)
app.include_router(intelligence.router, prefix=v1_prefix)
app.include_router(webhooks.router, prefix=v1_prefix)
app.include_router(sessions.router, prefix=v1_prefix)
app.include_router(gdpr.router, prefix=v1_prefix)
app.include_router(outcomes.router, prefix=v1_prefix)
app.include_router(prompts.router, prefix=v1_prefix)


@app.get("/health/live")
async def liveness_check():
    return JSONResponse(
        status_code=200,
        content={"status": "ok", "service": "quorum-api", "env": settings.APP_ENV},
    )


@app.get("/health/ready")
async def readiness_check():
    from app.core.database import engine

    checks = {"status": "ok", "service": "quorum-api", "env": settings.APP_ENV}

    # DB check
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        checks["db"] = "ok"
    except Exception as e:
        checks["db"] = f"error: {str(e)}"
        checks["status"] = "degraded"

    # Redis check (optional unless explicitly required)
    try:
        import redis.asyncio as aioredis

        r = aioredis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.aclose()
        checks["redis"] = "ok"
    except ImportError:
        checks["redis"] = "skipped (redis not installed)"
    except Exception as e:
        checks["redis"] = f"error: {str(e)}"
        if settings.REDIS_REQUIRED:
            checks["status"] = "degraded"

    status_code = 200 if checks["status"] == "ok" else 503
    return JSONResponse(status_code=status_code, content=checks)


@app.get("/health")
async def health_check():
    return await readiness_check()


@app.get("/")
async def root():
    return {
        "service": "Quorum API",
        "version": "1.0.0",
        "docs": "/docs",
    }
