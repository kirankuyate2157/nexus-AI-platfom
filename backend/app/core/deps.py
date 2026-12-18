"""FastAPI dependency providers (the composition root).

WHAT   Small ``Depends``-compatible functions that hand infrastructure to routes.
WHY    Routes stay thin and testable: they declare what they need, and tests can
       override providers with ``app.dependency_overrides``.
WHEN   Import the ``*Dep`` aliases in routers, e.g. ``settings: SettingsDep``.
HOW    ``Annotated[T, Depends(provider)]`` is the modern FastAPI style.
SEE ALSO  docs/01-ARCHITECTURE.md, docs/14-CODING-STANDARDS.md (section 1, SOLID).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.session import get_session


def get_redis() -> Redis:
    """Return a shared async Redis client for the current process."""
    return _redis_client()


@lru_cache
def _redis_client() -> Redis:
    """Create the Redis client once per process (cheap, connection-pooled)."""
    settings = get_settings()
    return Redis.from_url(settings.redis_url, decode_responses=True)


async def close_redis() -> None:
    """Close the shared Redis client (called from the app lifespan)."""
    if _redis_client.cache_info().currsize:
        await _redis_client().aclose()
        _redis_client.cache_clear()


SettingsDep = Annotated[Settings, Depends(get_settings)]
RedisDep = Annotated[Redis, Depends(get_redis)]
SessionDep = Annotated[AsyncSession, Depends(get_session)]


# Re-exported so ``from app.core.deps import SessionDep`` is all a router needs.
__all__ = [
    "RedisDep",
    "SessionDep",
    "SettingsDep",
    "close_redis",
    "get_redis",
]
