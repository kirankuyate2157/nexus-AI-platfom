"""Versioned API router: mount every /v1 route here.

WHAT   One place that composes feature routers under the ``/v1`` prefix.
WHY    URL versioning lets the contract evolve without breaking clients (docs/10).
WHEN   Add each new router (auth, threads, documents, ...) as phases land.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import health

api_router = APIRouter(prefix="/v1")
api_router.include_router(health.router)
