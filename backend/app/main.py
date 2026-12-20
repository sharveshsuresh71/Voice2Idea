
import logging
import os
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

settings = get_settings()

# Allowed frontend origins
DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://voice2-idea-h17zr1t0e-shark20.vercel.app",
]

# Read configured origins from environment
configured_origins = [
    origin.strip().rstrip("/")
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]

# Merge defaults with configured origins without duplicates
cors_origins = list(
    dict.fromkeys(DEFAULT_CORS_ORIGINS + configured_origins)
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logging.info("Voice Into Idea AI backend starting...")
    logging.info("Allowed CORS origins: %s", cors_origins)

    # Database schema is managed by Alembic.
    # Do not create tables automatically here.
    yield

    logging.info("Voice Into Idea AI backend shutting down...")


app = FastAPI(
    title="Voice Into Idea AI",
    version="0.2.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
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


# Register application routes
app.include_router(auth_router)
app.include_router(app_router)
app.include_router(features_router)


@app.get("/")
def root():
    return {
        "name": "Voice Into Idea AI",
        "status": "running",
        "version": "0.2.0",
    }


@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        db_ok = True

    except Exception:
        logging.exception("Database health check failed")
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "database": db_ok,
    }
