"""Shared test setup.

Set DATABASE_URL to a PostgreSQL URL (e.g. TEST_DATABASE_URL in CI) to run against Postgres +
pgvector. Without it, tests run against a throwaway SQLite file.
Each test starts from an empty schema produced by `alembic downgrade base` + `upgrade head`,
so migrations are exercised on every run.
"""

import hashlib
import math
import os
import re
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
os.environ.setdefault("DATABASE_URL", f"sqlite:///{BACKEND_DIR / 'test.db'}")
os.environ.setdefault("JWT_SECRET", "test-secret-with-enough-length-for-hs256")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")
os.environ["GEMINI_API_KEY"] = ""  # never call real providers from tests
os.environ["GROQ_API_KEY"] = ""

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402

from app.ai import provider  # noqa: E402
from app.database import engine  # noqa: E402
from app.memory import service as memory_service  # noqa: E402

DIM = 768


def fake_embed(text: str) -> list[float]:
    """Deterministic bag-of-words embedding: texts sharing words get high cosine similarity."""
    vec = [0.0] * DIM
    for token in re.findall(r"[a-z]+", text.lower()):
        idx = int(hashlib.md5(token.encode()).hexdigest(), 16) % DIM
        vec[idx] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


@pytest.fixture(autouse=True)
def clean_schema(monkeypatch):
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    command.downgrade(alembic_cfg, "base")
    command.upgrade(alembic_cfg, "head")
    monkeypatch.setattr(memory_service, "embed", fake_embed)
    monkeypatch.setattr(provider, "_sleep", lambda s: None)  # no real waiting during retry tests
    yield
    engine.dispose()


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)


FAKE_BLUEPRINT = {
    "title": "Smart Plant Monitoring System",
    "problem": "Plants are over- or under-watered.",
    "solution": "Soil moisture sensing with alerts.",
    "stem_categories": ["Biology", "Electronics", "IoT"],
    "difficulty": "Beginner",
    "materials": ["Soil moisture sensor", "Microcontroller"],
    "methodology": ["Calibrate sensor"],
    "experiments": ["Compare watered vs. unwatered plants"],
    "timeline": ["Week 1: build sensor"],
    "estimated_budget": {"currency": "USD", "estimated_total": 25, "items": []},
    "expected_outcomes": ["Automatic watering alerts"],
}


def register(client, email: str) -> dict:
    r = client.post("/api/auth/register", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
