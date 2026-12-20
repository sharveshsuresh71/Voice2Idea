"""pgvector extension and memory_embeddings table

On PostgreSQL the embedding column is vector(768) (pgvector). On SQLite (local dev only)
it is a JSON list, so the migration still runs there.

Revision ID: 0002_pgvector_memory
Revises: 0001_core_tables
Create Date: 2026-12-20
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision: str = "0002_pgvector_memory"
down_revision: Union[str, None] = "0001_core_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

EMBEDDING_DIM = 768


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        # Needs CREATE privilege on the database (Neon's default owner role has it).
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    embedding_type = Vector(EMBEDDING_DIM).with_variant(sa.JSON(), "sqlite")
    op.create_table(
        "memory_embeddings",
        sa.Column("fact_id", sa.String(36), sa.ForeignKey("memory_facts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("embedding", embedding_type, nullable=False),
    )
    op.create_index("ix_memory_embeddings_owner", "memory_embeddings", ["owner_id"])
    if bind.dialect.name == "postgresql":
        # Approximate nearest-neighbour index for cosine distance on larger memory stores.
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_memory_embeddings_cosine "
            "ON memory_embeddings USING hnsw (embedding vector_cosine_ops)"
        )


def downgrade() -> None:
    op.drop_index("ix_memory_embeddings_owner", table_name="memory_embeddings")
    op.drop_table("memory_embeddings")
    # The vector extension is intentionally left installed; other objects may depend on it.
