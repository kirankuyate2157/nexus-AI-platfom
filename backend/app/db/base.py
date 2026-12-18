"""Declarative base + database naming conventions.

WHAT   The single ``Base`` every SQLAlchemy model inherits from.
WHY    One metadata object lets Alembic autogenerate migrations for all models,
       and explicit naming conventions keep constraint names stable across
       databases (important when migrations must be reversible).
WHEN   Every table model in ``app/db/models/``.
HOW    SQLAlchemy 2.0 typed declarative mapping (``Mapped[...]`` + ``mapped_column``).
SEE ALSO  docs/06-DATABASE-DATA.md.
"""

from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Deterministic constraint/index names. Postgres itself generates names when
# omitted, but they differ between environments, which makes migrations fragile.
NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
