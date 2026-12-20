import logging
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


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Schema is managed by Alembic. The Docker start command runs `alembic upgrade head` before
    # uvicorn, so the app does not create tables itself.
    yield


app = FastAPI(title="Voice Into Idea AI", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router)
app.include_router(app_router)
app.include_router(features_router)


@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    # Always 200 when the process is up, so Render does not restart the service over a brief DB blip.
    # The body reports the database state for monitoring.
    return {"status": "ok" if db_ok else "degraded", "database": db_ok}
