"""Migration checks: the models and the Alembic history must agree, and the schema must be reversible."""

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.config import Config

from app.database import Base, engine
from tests.conftest import BACKEND_DIR


def _cfg() -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    return cfg


def test_models_match_migrations():
    """`alembic revision --autogenerate` would produce nothing if this passes."""
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    # Ignore the pgvector HNSW index, which is created by raw SQL in migration 0002.
    meaningful = [d for d in diff if not (isinstance(d, tuple) and d[0] in ("add_index", "remove_index") and "cosine" in str(d))]
    assert meaningful == [], f"model/migration drift: {meaningful}"


def test_downgrade_and_upgrade_round_trip():
    cfg = _cfg()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0001_core_tables")
    command.upgrade(cfg, "head")
