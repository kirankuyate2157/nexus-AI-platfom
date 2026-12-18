"""Settings: typed, validated application configuration (12-factor).

WHAT   One Settings object built from environment variables (or a local .env).
WHY    Config is read once, validated at startup, and injected everywhere. A bad
       value fails immediately with a clear error instead of crashing mid-request.
WHEN   Import ``get_settings()`` wherever config is needed. Never call ``os.getenv``
       outside this module (docs/14 section 7).
HOW    pydantic-settings maps env vars case-insensitively to fields
       (``DATABASE_URL`` -> ``database_url``) and coerces/validates the types.
TRADE-OFFS   A cached global settings object is simple and fast. For tests,
       construct ``Settings(...)`` directly or clear the cache.
SEE ALSO  docs/03-TECH-DECISIONS.md, docs/04-ENVIRONMENT-SETUP.md section 4.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All runtime configuration, validated on construction."""

    model_config = SettingsConfigDict(
        # Look in the backend dir first, then the repo root (works both when
        # running from backend/ and from the repository root).
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",  # forward-compatible: later phases add more keys
        case_sensitive=False,
    )

    # --- App ---------------------------------------------------------------
    app_env: Literal["dev", "test", "staging", "prod"] = "dev"
    # Secrets use SecretStr so they never appear in logs or repr().
    app_secret_key: SecretStr = SecretStr("change-me-in-production")
    app_host: str = "0.0.0.0"  # noqa: S104 - containers must listen on all interfaces
    app_port: int = 8000
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # --- Data stores -------------------------------------------------------
    database_url: str = "postgresql+asyncpg://nexus:nexus@localhost:5432/nexus"
    redis_url: str = "redis://localhost:6379/0"

    # --- Object storage (MinIO locally, S3 in production) ------------------
    s3_endpoint: str = "http://localhost:9000"
    s3_bucket: str = "nexus-docs"
    s3_access_key: str = "minio"
    s3_secret_key: SecretStr = SecretStr("minio12345")
    s3_region: str = "us-east-1"

    # --- Limits & safety (filled out in later phases) ----------------------
    rate_limit_per_min: int = 60
    context_max_tokens: int = 8000
    pii_policy: Literal["mask", "tokenise", "block", "off"] = "mask"

    @field_validator("database_url")
    @classmethod
    def _require_async_driver(cls, value: str) -> str:
        """Fail fast if someone configures a sync driver.

        WHY: our whole request path is async; a sync driver would block the event loop.
        """
        if not value.startswith("postgresql+asyncpg://"):
            raise ValueError(
                "DATABASE_URL must use the async driver: postgresql+asyncpg://user:pass@host:port/db"
            )
        return value

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalise_log_level(cls, value: str) -> str:
        """Accept ``info`` as well as ``INFO``."""
        return value.upper()


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings singleton.

    Cached so env parsing happens once. Tests can call
    ``get_settings.cache_clear()`` after monkeypatching the environment.
    """
    return Settings()
