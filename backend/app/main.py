"""Hardened FastAPI entry point for Voice Into Idea AI.

Includes strict CORS, baseline security headers, request-size checks and
process-local abuse throttling. For multi-instance production deployments,
replace the in-memory limiter with a shared Redis-backed limiter.
"""

import logging
import re
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from threading import Lock

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.features import router as features_router
from app.api.routes import router as app_router
from app.auth.routes import router as auth_router
from app.config import get_settings
from app.database import engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://voice2-idea.vercel.app",
]
configured_origins = [
    origin.strip().rstrip("/")
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]
cors_origins = list(dict.fromkeys(DEFAULT_CORS_ORIGINS + configured_origins))
VERCEL_PREVIEW_ORIGIN_REGEX = r"^https://voice2-idea-[a-z0-9-]+-shark20\.vercel\.app$"

# Limits are intentionally conservative; tune after observing legitimate traffic.
MAX_REQUEST_BYTES = 1_000_000  # 1 MB
RATE_RULES = {
    "/api/auth/register": (5, 600),       # 5 requests per 10 minutes per client IP
    "/api/auth/login": (10, 900),         # 10 requests per 15 minutes per client IP
    "/api/ideas/generate": (20, 60),      # 20 requests per minute per client IP
    "/api/ideas/refine": (20, 60),
    "/api/mentor/chat": (20, 60),
    "/api/voice/translate": (20, 60),
    "/api/voice/normalize": (20, 60),
    "/api/lab/simulate": (30, 60),
    "/api/lab/compare": (30, 60),
}
_hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_hits_lock = Lock()


def _client_key(request: Request) -> str:
    # With Render's proxy-header support enabled, request.client.host is the
    # proxy-validated client address. Do not trust arbitrary X-Forwarded-For.
    return request.client.host if request.client else "unknown"


def _rate_limited(ip: str, path: str) -> tuple[bool, int]:
    rule = RATE_RULES.get(path)
    if not rule:
        return False, 0
    limit, window = rule
    now = time.monotonic()
    key = (ip, path)
    with _hits_lock:
        bucket = _hits[key]
        while bucket and now - bucket[0] >= window:
            bucket.popleft()
        if len(bucket) >= limit:
            retry_after = max(1, int(window - (now - bucket[0])))
            return True, retry_after
        bucket.append(now)
    return False, 0


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Voice Into Idea AI backend starting...")
    logger.info("Configured CORS origins: %s", cors_origins)
    yield
    logger.info("Voice Into Idea AI backend shutting down...")


app = FastAPI(
    title="Voice Into Idea AI",
    version="0.3.0",
    lifespan=lifespan,
    docs_url=None if getattr(settings, "environment", "development").lower() == "production" else "/docs",
    redoc_url=None if getattr(settings, "environment", "development").lower() == "production" else "/redoc",
    openapi_url=None if getattr(settings, "environment", "development").lower() == "production" else "/openapi.json",
)


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    # Reject oversized JSON/API requests before parsing them.
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_REQUEST_BYTES:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request body is too large."},
                )
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length."})

    limited, retry_after = _rate_limited(_client_key(request), request.url.path)
    if limited:
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests. Please wait and try again."},
            headers={"Retry-After": str(retry_after)},
        )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(self), geolocation=()"
    response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else "no-cache"
    response.headers["Cross-Origin-Resource-Policy"] = "same-site"
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=VERCEL_PREVIEW_ORIGIN_REGEX,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "Origin"],
    max_age=600,
)

app.include_router(auth_router)
app.include_router(app_router)
app.include_router(features_router)


@app.get("/")
def root():
    return {"name": "Voice Into Idea AI", "status": "running", "version": "0.3.0"}


@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        logger.exception("Database health check failed")
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "database": db_ok}
