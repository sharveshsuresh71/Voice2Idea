
import logging
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.features import router as features_router
from app.api.routes import router as app_router
from app.auth.routes import router as auth_router
from app.config import get_settings
from app.database import engine


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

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

cors_origins = list(
    dict.fromkeys(DEFAULT_CORS_ORIGINS + configured_origins)
)

# Match Vercel deployment URLs for this project only.
# Example:
# voice2-idea-abc123-shark20.vercel.app
VERCEL_PREVIEW_ORIGIN_REGEX = (
    r"^https://voice2-idea-[a-z0-9-]+-shark20\.vercel\.app$"
)


# --------------------------------------------------
# APPLICATION LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Voice Into Idea AI backend starting...")
    logger.info("Allowed CORS origins: %s", cors_origins)

    yield

    logger.info("Voice Into Idea AI backend shutting down...")


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="Voice Into Idea AI",
    version="0.2.0",
    lifespan=lifespan,
)


# --------------------------------------------------
# CORS MIDDLEWARE
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=VERCEL_PREVIEW_ORIGIN_REGEX,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
        "Origin",
    ],
)


# --------------------------------------------------
# APPLICATION ROUTERS
# --------------------------------------------------

app.include_router(auth_router)
app.include_router(app_router)
app.include_router(features_router)


# --------------------------------------------------
# ROOT ENDPOINT
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "name": "Voice Into Idea AI",
        "status": "running",
        "version": "0.2.0",
    }


# --------------------------------------------------
# DATABASE HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        db_ok = True

    except Exception:
        logger.exception("Database health check failed")
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "database": db_ok,
    }

