"""Persistent student memory.

Structured facts live in `memory_facts`; each fact may have one embedding in `memory_embeddings`.
Retrieval is always scoped to the owner. On PostgreSQL similarity uses pgvector (`<=>`, cosine
distance). On SQLite (local tests only) the same ranking is computed in Python.
"""

import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.provider import embed
from app.models.entities import MemoryEmbedding, MemoryFact

ALLOWED_KINDS = {"preference", "decision", "progress", "discovery"}


def remember(db: Session, owner_id: str, kind: str, content: str, project_id: str | None = None) -> MemoryFact:
    if kind not in ALLOWED_KINDS:
        raise ValueError(f"unknown memory kind: {kind}")
    fact = MemoryFact(owner_id=owner_id, project_id=project_id, kind=kind, content=content[:1000])
    db.add(fact)
    db.flush()  # assigns fact.id
    vector = embed(fact.content)
    if vector is not None:
        db.add(MemoryEmbedding(fact_id=fact.id, owner_id=owner_id, embedding=vector))
    return fact


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def search(db: Session, owner_id: str, query: str, k: int = 5) -> list[MemoryFact]:
    """Most relevant facts for this owner. Falls back to most recent facts if no embedding is available."""
    query_vec = embed(query)
    if query_vec is None:
        return recent(db, owner_id, k)

    if db.get_bind().dialect.name == "postgresql":
        stmt = (
            select(MemoryFact)
            .join(MemoryEmbedding, MemoryEmbedding.fact_id == MemoryFact.id)
            .where(MemoryEmbedding.owner_id == owner_id, MemoryFact.owner_id == owner_id)
            .order_by(MemoryEmbedding.embedding.cosine_distance(query_vec))
            .limit(k)
        )
        return list(db.scalars(stmt))

    # SQLite fallback for local development and tests.
    rows = db.execute(
        select(MemoryFact, MemoryEmbedding.embedding)
        .join(MemoryEmbedding, MemoryEmbedding.fact_id == MemoryFact.id)
        .where(MemoryEmbedding.owner_id == owner_id, MemoryFact.owner_id == owner_id)
    ).all()
    ranked = sorted(rows, key=lambda r: _cosine(query_vec, list(r[1])), reverse=True)
    return [fact for fact, _ in ranked[:k]]


def recent(db: Session, owner_id: str, k: int = 5) -> list[MemoryFact]:
    return list(
        db.scalars(
            select(MemoryFact)
            .where(MemoryFact.owner_id == owner_id)
            .order_by(MemoryFact.created_at.desc())
            .limit(k)
        )
    )


def as_context(facts: list[MemoryFact]) -> str:
    return "\n".join(f"- [{f.kind}] {f.content}" for f in facts)
