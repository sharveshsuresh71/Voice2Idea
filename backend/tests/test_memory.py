"""Semantic memory: storage, similarity ranking, and per-owner isolation.

Runs on whichever database DATABASE_URL points to. On PostgreSQL this exercises the pgvector
`<=>` query; on SQLite it exercises the Python fallback with identical expected results.
"""

from sqlalchemy import select

from app.database import SessionLocal
from app.memory import service as memory
from app.models.entities import MemoryEmbedding, MemoryFact, User


def _make_user(db, email: str) -> User:
    u = User(email=email, password_hash="x", display_name="")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_search_ranks_by_meaning_for_one_owner():
    db = SessionLocal()
    try:
        owner = _make_user(db, "owner@example.com")
        memory.remember(db, owner.id, "progress", "Soil moisture sensor calibration finished for the plant project")
        memory.remember(db, owner.id, "discovery", "Built a volcano model using baking soda and vinegar")
        memory.remember(db, owner.id, "preference", "Prefers budgets under twenty dollars")
        db.commit()

        top = memory.search(db, owner.id, "continue my plant moisture sensor project", k=1)
        assert len(top) == 1
        assert "plant" in top[0].content.lower()
    finally:
        db.close()


def test_memory_is_isolated_between_owners():
    db = SessionLocal()
    try:
        alice = _make_user(db, "alice-mem@example.com")
        bob = _make_user(db, "bob-mem@example.com")
        memory.remember(db, alice.id, "progress", "Alice secret robot arm project with servo motors")
        db.commit()

        assert memory.search(db, bob.id, "robot arm servo motors", k=5) == []
        assert memory.recent(db, bob.id, k=5) == []
        alice_hits = memory.search(db, alice.id, "robot arm servo motors", k=5)
        assert len(alice_hits) == 1
    finally:
        db.close()


def test_embedding_rows_belong_to_fact_owner():
    db = SessionLocal()
    try:
        owner = _make_user(db, "consistency@example.com")
        fact = memory.remember(db, owner.id, "discovery", "Solar oven project")
        db.commit()
        row = db.scalar(select(MemoryEmbedding).where(MemoryEmbedding.fact_id == fact.id))
        assert row is not None and row.owner_id == owner.id
        assert len(list(row.embedding)) == 768
    finally:
        db.close()


def test_missing_embedding_falls_back_to_recent(monkeypatch):
    monkeypatch.setattr(memory, "embed", lambda text: None)
    db = SessionLocal()
    try:
        owner = _make_user(db, "noembed@example.com")
        memory.remember(db, owner.id, "discovery", "First idea")
        memory.remember(db, owner.id, "discovery", "Second idea")
        db.commit()
        facts = memory.search(db, owner.id, "anything", k=1)
        assert len(facts) == 1
        assert db.scalar(select(MemoryEmbedding)) is None
        assert isinstance(facts[0], MemoryFact)
    finally:
        db.close()
