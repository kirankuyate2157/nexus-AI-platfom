"""Holds every ORM model; importing this package registers them on Base.metadata.

WHY: Alembic autogenerate compares Base.metadata against the database, so each
model module must be imported somewhere before that comparison happens.
"""

from __future__ import annotations

# Re-export models here as they are added, e.g.:
# from app.db.models.user import User

__all__: list[str] = []
