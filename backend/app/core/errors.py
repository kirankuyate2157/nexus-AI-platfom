"""Domain exceptions + RFC 7807 ``problem+json`` mapping.

WHAT   A small exception hierarchy for business failures, and the one place that
       translates exceptions into HTTP responses.
WHY    Services raise meaningful domain errors (``QuotaExceeded``) without importing
       FastAPI. The API layer maps them to status codes. RFC 7807 gives clients a
       standard, machine-readable error shape (docs/10).
WHEN   Raise ``NexusError`` subclasses from services/domain. Register handlers in
       ``create_app`` via :func:`register_exception_handlers`.
HOW    ``application/problem+json`` body: ``type``, ``title``, ``status``, ``detail``,
       ``instance`` and our ``request_id`` for correlation.
TRADE-OFFS   Problem+json is slightly more verbose than ``{"error": "..."}`` but is a
       real standard and plays nicely with API gateways and client libraries.
SEE ALSO  docs/10-API-DESIGN.md, docs/14-CODING-STANDARDS.md section 6.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = structlog.get_logger(__name__)

PROBLEM_CONTENT_TYPE = "application/problem+json"


class NexusError(Exception):
    """Base class for expected, domain-level failures."""

    status_code: int = HTTPStatus.INTERNAL_SERVER_ERROR
    code: str = "internal_error"
    title: str = "Internal Server Error"

    def __init__(self, detail: str = "", *, headers: dict[str, str] | None = None) -> None:
        super().__init__(detail or self.title)
        self.detail = detail or self.title
        self.headers = headers or {}


class NotFoundError(NexusError):
    """The requested resource does not exist (or is invisible to this tenant)."""

    status_code = HTTPStatus.NOT_FOUND
    code = "not_found"
    title = "Not Found"


class PermissionDeniedError(NexusError):
    """Authenticated, but not allowed to perform this action."""

    status_code = HTTPStatus.FORBIDDEN
    code = "permission_denied"
    title = "Forbidden"


class ValidationFailedError(NexusError):
    """Input is syntactically valid but semantically wrong."""

    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "validation_failed"
    title = "Validation Failed"


class ProviderUnavailableError(NexusError):
    """An upstream dependency (LLM, vector DB, ...) failed or timed out."""

    status_code = HTTPStatus.BAD_GATEWAY
    code = "provider_unavailable"
    title = "Upstream Provider Unavailable"


class QuotaExceededError(NexusError):
    """Tenant hit a rate or token limit."""

    status_code = HTTPStatus.TOO_MANY_REQUESTS
    code = "quota_exceeded"
    title = "Quota Exceeded"


class GuardrailBlockedError(NexusError):
    """Safety pipeline blocked the input or output."""

    status_code = HTTPStatus.BAD_REQUEST
    code = "guardrail_blocked"
    title = "Request Blocked by Safety Policy"


def _problem(
    request: Request,
    *,
    status: int,
    title: str,
    detail: str,
    code: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build an RFC 7807 response with request correlation."""
    request_id = getattr(request.state, "request_id", None)
    body: dict[str, Any] = {
        "type": f"https://nexus.example/errors/{code}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
    }
    if request_id:
        body["request_id"] = request_id
    return JSONResponse(
        status_code=status,
        content=body,
        media_type=PROBLEM_CONTENT_TYPE,
        headers=headers,
    )


async def nexus_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Map a :class:`NexusError` to problem+json."""
    assert isinstance(exc, NexusError)
    return _problem(
        request,
        status=exc.status_code,
        title=exc.title,
        detail=exc.detail,
        code=exc.code,
        headers=exc.headers,
    )


async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Map Starlette/FastAPI ``HTTPException`` to problem+json."""
    assert isinstance(exc, StarletteHTTPException)
    status = exc.status_code
    try:
        title = HTTPStatus(status).phrase
    except ValueError:  # non-standard status code
        title = "HTTP Error"
    return _problem(
        request,
        status=status,
        title=title,
        detail=str(exc.detail),
        code=f"http_{status}",
        headers=dict(exc.headers or {}),
    )


async def validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Map Pydantic request validation errors to problem+json."""
    assert isinstance(exc, RequestValidationError)
    errors = exc.errors()
    # Keep the message short but actionable: field path + reason.
    detail = "; ".join(
        f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}" for err in errors
    )
    return _problem(
        request,
        status=HTTPStatus.UNPROCESSABLE_ENTITY,
        title="Request Validation Failed",
        detail=detail or "Invalid request body",
        code="request_validation_failed",
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Last-resort handler: log the error, never leak internals to the client."""
    logger.exception("unhandled_exception", path=request.url.path)
    return _problem(
        request,
        status=HTTPStatus.INTERNAL_SERVER_ERROR,
        title="Internal Server Error",
        detail="An unexpected error occurred. Use the request_id when reporting it.",
        code="internal_error",
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach every handler to a FastAPI app (called once in the app factory)."""
    app.add_exception_handler(NexusError, nexus_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
