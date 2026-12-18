"""Async database engine and session factory.

WHAT   Creates the SQLAlchemy async engine and per-request sessions.
WHY    asyncpg is a native async Postgres driver: no thread blocked while the DB
       works, so one worker can serve many concurrent requests.
WHEN   ``get_session`` is used as a FastAPI dependency; the engine is disposed on
       application shutdown.
HOW    An engine owns a connection pool. ``async_sessionmaker`` hands out sessions
       bound to that pool. ``expire_on_commit=False`` keeps loaded attributes usable
       after commit (we often read the object to build a response).
TRADE-OFFS   Pool size is a per-process budget: pods x pool_size must stay under
       Postgres ``max_connections`` (or use PgBouncer, docs/03).
SEE ALSO  docs/06-DATABASE-DATA.md, docs/12-SCALING-PRODUCTION.md.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings


@lru_cache
def get_engine() -> AsyncEngine:
    """Return the process-wide async engine.

    ``pool_pre_ping`` validates a pooled connection before use, which avoids
    "server closed the connection unexpectedly" after DB restarts or idle timeouts.
    """
    settings = get_settings()
    return create_async_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        echo=False,
    )


@lru_cache
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the session factory bound to the shared engine."""
    return async_sessionmaker(
        get_engine(),
        expire_on_commit=False,
        autoflush=False,
    )


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: yield one session per request and close it after.

    The session is *not* committed automatically. Services decide transaction
    boundaries with ``async with session.begin()`` or an explicit commit.
    """
    async with get_session_factory()() as session:
        yield session


async def dispose_engine() -> None:
    """Close pooled connections and reset the caches (called on shutdown/tests)."""
    if get_engine.cache_info().currsize:
        await get_engine().dispose()
        get_engine.cache_clear()
        get_session_factory.cache_clear()
