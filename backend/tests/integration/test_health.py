"""Integration test: /v1/health against the real local stack (T0.3).

Skipped unless ``NEXUS_INTEGRATION=1``: it needs Postgres, Redis and S3 running
(``make up``) and the host-side URLs from .env.
"""

from __future__ import annotations

import os

import httpx
import pytest
from app.main import create_app

pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    os.getenv("NEXUS_INTEGRATION") != "1",
    reason="needs the docker stack; set NEXUS_INTEGRATION=1 to run",
)
async def test_health_reports_all_dependencies_ok() -> None:
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/v1/health")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"] == {"database": "ok", "redis": "ok", "s3": "ok"}
