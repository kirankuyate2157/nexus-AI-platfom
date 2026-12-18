"""/v1/health: liveness and readiness of the app's dependencies.

WHAT   Reports whether the API can reach Postgres, Redis and S3.
WHY    Load balancers and Kubernetes probes need a cheap, honest answer:
       process alive (liveness) and dependencies reachable (readiness).
WHEN   Polled by orchestrators and humans (``curl localhost:8000/v1/health``).
HOW    Each dependency gets a tiny, timeout-bounded probe; results are gathered
       concurrently. Any failure flips the response to 503 "degraded" without
       leaking internal details (only the exception type).
TRADE-OFFS   Hitting real dependencies is accurate but can be slow under outage;
       probes are bounded by client timeouts so they fail fast.
SEE ALSO  docs/13-TESTING-EVALS-OBSERVABILITY.md, docs/12-SCALING-PRODUCTION.md.
"""

from __future__ import annotations

import asyncio
from typing import Any

import aioboto3
import structlog
from botocore.config import Config
from fastapi import APIRouter, Response, status
from redis.asyncio import Redis
from sqlalchemy import text

from app.core.config import Settings, get_settings
from app.db.session import get_engine

router = APIRouter(tags=["health"])
logger = structlog.get_logger(__name__)

_CHECK_TIMEOUT_SECONDS = 3.0


async def _check_database() -> str:
    """``SELECT 1`` through the async engine."""
    try:
        async with get_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
        return "ok"
    except Exception as exc:
        logger.warning("health_check_failed", dependency="database", error=type(exc).__name__)
        return f"error: {type(exc).__name__}"


async def _check_redis() -> str:
    """PING the shared Redis client."""
    client: Redis = Redis.from_url(get_settings().redis_url, decode_responses=True)
    try:
        await client.ping()
        return "ok"
    except Exception as exc:
        logger.warning("health_check_failed", dependency="redis", error=type(exc).__name__)
        return f"error: {type(exc).__name__}"
    finally:
        await client.aclose()


async def _check_s3(settings: Settings) -> str:
    """HEAD the documents bucket to prove credentials + endpoint work."""
    session = aioboto3.Session()
    try:
        async with session.client(
            "s3",
            endpoint_url=settings.s3_endpoint,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key.get_secret_value(),
            region_name=settings.s3_region,
            # GOTCHA: custom S3 endpoints (Moto, MinIO) usually need path-style
            # addressing (http://host/bucket); the default virtual-host style
            # (http://bucket.host) only works with real AWS DNS.
            config=Config(s3={"addressing_style": "path"}, retries={"max_attempts": 2}),
        ) as s3:
            await s3.head_bucket(Bucket=settings.s3_bucket)
        return "ok"
    except Exception as exc:
        logger.warning("health_check_failed", dependency="s3", error=type(exc).__name__)
        return f"error: {type(exc).__name__}"


async def _probe(coro: Any) -> str:
    """Run a probe with a hard timeout so health never hangs."""
    try:
        result: str = await asyncio.wait_for(coro, timeout=_CHECK_TIMEOUT_SECONDS)
        return result
    except TimeoutError:
        return "error: Timeout"


@router.get(
    "/health",
    summary="Health check",
    responses={503: {"description": "One or more dependencies are unavailable"}},
)
async def health(response: Response) -> dict[str, object]:
    """Return dependency status as JSON; HTTP 503 when anything is down."""
    settings = get_settings()
    database, redis_status, s3 = await asyncio.gather(
        _probe(_check_database()),
        _probe(_check_redis()),
        _probe(_check_s3(settings)),
    )
    checks = {"database": database, "redis": redis_status, "s3": s3}
    healthy = all(value == "ok" for value in checks.values())
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "ok" if healthy else "degraded", "checks": checks}
