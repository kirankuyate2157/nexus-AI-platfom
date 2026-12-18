"""Application factory: wires config, logging, middleware and routes.

WHAT   ``create_app()`` builds the FastAPI instance; ``app`` is the import target
       (``uvicorn app.main:app``).
WHY    A factory keeps the app testable (each test can build an isolated instance)
       and makes startup/shutdown resources explicit in the lifespan.
WHEN   Imported by uvicorn/gunicorn and by tests.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.deps import close_redis
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.db.session import dispose_engine

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Startup/shutdown: configure logging, then release pooled resources."""
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info("app_starting", env=settings.app_env, version="0.1.0")
    try:
        yield
    finally:
        await close_redis()
        await dispose_engine()
        logger.info("app_stopped")


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(
        title="Nexus API",
        description="Multi-tenant RAG + agent chat SaaS. See docs/10-API-DESIGN.md.",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )
    # Middleware is applied outermost-last: this one wraps everything.
    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
