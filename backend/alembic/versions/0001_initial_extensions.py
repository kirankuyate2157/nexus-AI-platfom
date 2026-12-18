"""Initial migration: install Postgres extensions used across the project.

WHAT   Enables pgvector (embeddings), citext (case-insensitive email/text),
       pg_trgm (fuzzy text search for BM25-ish retrieval) and pgcrypto
       (gen_random_uuid / digest helpers).
WHY    Extensions are database-wide capabilities; creating them once, up front,
       keeps later migrations focused on tables.
WHEN   First migration; runs before any table exists.
TRADE-OFFS   Extensions require superuser (or a managed-DB allow-list). The
       production role story is documented in Phase 1 (RLS + app role).
SEE ALSO  docs/06-DATABASE-DATA.md, docs/07-RAG-DEEP-DIVE.md.

Revision ID: 0001
Revises:
Create Date: 2026-12-18
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Order matters for downgrade (we drop in reverse).
EXTENSIONS: tuple[str, ...] = ("vector", "citext", "pg_trgm", "pgcrypto")


def upgrade() -> None:
    for extension in EXTENSIONS:
        op.execute(f'CREATE EXTENSION IF NOT EXISTS "{extension}"')


def downgrade() -> None:
    for extension in reversed(EXTENSIONS):
        op.execute(f'DROP EXTENSION IF EXISTS "{extension}"')
