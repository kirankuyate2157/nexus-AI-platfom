"""Structured logging with secret redaction.

WHAT   JSON logs (one object per event) carrying request_id, level and timestamp.
WHY    Machines can filter/search JSON (jq, Loki, Datadog); free-form text cannot.
       Redaction keeps passwords, tokens and API keys out of logs (docs/09).
WHEN   Always, via ``structlog.get_logger(__name__)`` in every module. Never ``print``.
HOW    structlog builds an ``event_dict`` through a processor chain; we insert a
       redaction processor before the JSON renderer.
TRADE-OFFS   JSON is hard to read in a terminal: pipe through ``jq`` or switch the
       renderer to ``ConsoleRenderer`` locally. Redaction is key-based, so a secret
       hidden inside an innocently-named field can still leak: keep secrets in SecretStr.
SEE ALSO  docs/09-SAFETY-DATA-PROTECTION.md, docs/14-CODING-STANDARDS.md section 7.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import structlog
from structlog.typing import EventDict, WrappedLogger

# Key names that usually hold secrets. Matched case-insensitively as a substring,
# so "db_password", "Authorization" and "openai_api_key" are all redacted.
_SENSITIVE_KEY = re.compile(
    r"(password|passwd|secret|token|api[_-]?key|authorization|cookie|credential)",
    re.IGNORECASE,
)

# Bearer tokens can be embedded inside an otherwise harmless string value.
_BEARER = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+")

REDACTED = "***REDACTED***"


def _redact_value(value: Any, key: str = "") -> Any:
    """Recursively mask sensitive keys and bearer tokens.

    Args:
        value: Any log value (str, dict, list, number, ...).
        key: The field name ``value`` was stored under.

    Returns:
        A copy of ``value`` with secrets masked.
    """
    if key and _SENSITIVE_KEY.search(key):
        return REDACTED
    if isinstance(value, dict):
        return {k: _redact_value(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact_value(item) for item in value]
    if isinstance(value, str):
        return _BEARER.sub(r"\1" + REDACTED, value)
    return value


def add_redaction_processor(
    logger: WrappedLogger, method_name: str, event_dict: EventDict
) -> EventDict:
    """structlog processor: mask secrets before the event is rendered."""
    del logger, method_name  # unused, required by the processor signature
    return {key: _redact_value(value, key) for key, value in event_dict.items()}


def configure_logging(level: str = "INFO") -> None:
    """Configure structlog + stdlib logging once at application startup.

    Args:
        level: Minimum level name (``DEBUG``, ``INFO``, ``WARNING``, ``ERROR``).

    Example:
        >>> configure_logging("INFO")
        >>> log = structlog.get_logger(__name__)
        >>> log.info("started", port=8000)  # doctest: +SKIP
    """
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    shared_processors: list[Any] = [
        # Merge request_id/path/method bound by the middleware into every event.
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        add_redaction_processor,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    structlog.configure(
        processors=[*shared_processors, structlog.processors.JSONRenderer()],
        wrapper_class=structlog.make_filtering_bound_logger(numeric_level),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Route stdlib loggers (uvicorn, sqlalchemy, ...) through the same level.
    logging.basicConfig(level=numeric_level, format="%(message)s")
