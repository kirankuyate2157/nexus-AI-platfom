"""Request-context ASGI middleware: request id + timing.

WHAT   Assigns (or propagates) an ``X-Request-ID``, binds it to the logging
       context, measures duration, and echoes both back in response headers.
WHY    One id correlates every log line, error body and trace for a request.
WHEN   Registered outermost in the app factory so everything downstream sees it.
HOW    A pure ASGI middleware (not ``BaseHTTPMiddleware``) so it never buffers or
       breaks streaming responses (SSE is a core feature in Phase 2).
TRADE-OFFS   Pure ASGI is a little more code than BaseHTTPMiddleware, but it is
       transparent for streaming and background tasks.
SEE ALSO  docs/10-API-DESIGN.md, docs/13-TESTING-EVALS-OBSERVABILITY.md.
"""

from __future__ import annotations

import time
import uuid

import structlog
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

REQUEST_ID_HEADER = "X-Request-ID"
PROCESS_TIME_HEADER = "X-Process-Time-Ms"

logger = structlog.get_logger(__name__)


class RequestContextMiddleware:
    """ASGI middleware that adds request correlation and timing."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            # Lifespan/websocket scopes pass through untouched.
            await self.app(scope, receive, send)
            return

        incoming_headers = dict(scope.get("headers") or [])
        incoming_id = incoming_headers.get(REQUEST_ID_HEADER.lower().encode())
        request_id = incoming_id.decode() if incoming_id else uuid.uuid4().hex

        # Starlette's Request.state reads from scope["state"], so this makes
        # request.state.request_id available to exception handlers too.
        scope.setdefault("state", {})["request_id"] = request_id

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=scope.get("method"),
            path=scope.get("path"),
        )

        start = time.perf_counter()

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers[REQUEST_ID_HEADER] = request_id
                headers[PROCESS_TIME_HEADER] = f"{(time.perf_counter() - start) * 1000:.1f}"
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        finally:
            duration_ms = round((time.perf_counter() - start) * 1000, 1)
            logger.info("request_finished", duration_ms=duration_ms)
            structlog.contextvars.clear_contextvars()
