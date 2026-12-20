import uuid
from datetime import datetime, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import EMBEDDING_DIM
from app.database import Base

# pgvector column on PostgreSQL; JSON list on SQLite (local dev/tests only, no SQL similarity).
EmbeddingType = Vector(EMBEDDING_DIM).with_variant(JSON(), "sqlite")


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(120), default="")
    education_level: Mapped[str] = mapped_column(String(60), default="high_school")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    projects: Mapped[list["Project"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    memories: Mapped[list["MemoryFact"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    original_idea: Mapped[str] = mapped_column(Text)
    blueprint: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(30), default="planning")
    milestones: Mapped[list] = mapped_column(JSON, default=list)
    observations: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    owner: Mapped[User] = relationship(back_populates="projects")


class MemoryFact(Base):
    """Structured, durable facts about a student. Raw chat logs are not stored here."""

    __tablename__ = "memory_facts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    project_id: Mapped[str | None] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    kind: Mapped[str] = mapped_column(String(40))  # preference | decision | progress | discovery
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    owner: Mapped[User] = relationship(back_populates="memories")
    embedding: Mapped["MemoryEmbedding | None"] = relationship(
        back_populates="fact", cascade="all, delete-orphan", uselist=False
    )


class MemoryEmbedding(Base):
    """Semantic vector for one memory fact. owner_id is duplicated so every search filters by owner."""

    __tablename__ = "memory_embeddings"
    __table_args__ = (Index("ix_memory_embeddings_owner", "owner_id"),)

    fact_id: Mapped[str] = mapped_column(
        ForeignKey("memory_facts.id", ondelete="CASCADE"), primary_key=True
    )
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    embedding: Mapped[list[float]] = mapped_column(EmbeddingType)

    fact: Mapped[MemoryFact] = relationship(back_populates="embedding")
