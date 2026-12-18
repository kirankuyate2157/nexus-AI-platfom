"""Unit tests for Settings: validation and env mapping (T0.3).

These tests never touch a real database; they only prove the config contract.
"""

from __future__ import annotations

import pytest
from app.core.config import Settings, get_settings
from pydantic import ValidationError


def test_defaults_are_valid() -> None:
    settings = Settings(_env_file=None)
    assert settings.app_env == "dev"
    assert settings.database_url.startswith("postgresql+asyncpg://")


def test_sync_database_driver_is_rejected() -> None:
    with pytest.raises(ValidationError, match="asyncpg"):
        Settings(_env_file=None, database_url="postgresql://nexus:nexus@localhost:5432/nexus")


def test_log_level_is_normalised() -> None:
    assert Settings(_env_file=None, log_level="debug").log_level == "DEBUG"


def test_env_vars_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "5")
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert settings.app_env == "test"
        assert settings.rate_limit_per_min == 5
    finally:
        get_settings.cache_clear()


def test_secrets_are_not_exposed_in_repr() -> None:
    settings = Settings(_env_file=None, app_secret_key="super-secret")
    assert "super-secret" not in repr(settings)
