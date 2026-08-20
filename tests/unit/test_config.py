"""Tests for `app.config.Settings`."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from app.config import Settings, get_settings


@pytest.fixture(autouse=True)
def _clear_cache() -> Iterator[None]:
    """Reset the lru_cache on get_settings between tests."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_settings_defaults() -> None:
    s = Settings()
    assert s.open_meteo_base_url == "https://api.open-meteo.com/v1"
    assert s.open_meteo_geocoding_url == "https://geocoding-api.open-meteo.com/v1"
    assert s.request_timeout_sec == 10.0
    assert s.max_retries == 3
    assert s.database_url == "sqlite+aiosqlite:///./web_bulk.db"
    assert s.app_name == "web-bulk"
    assert s.debug is False


def test_settings_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEB_BULK_REQUEST_TIMEOUT_SEC", "5.5")
    monkeypatch.setenv("WEB_BULK_MAX_RETRIES", "7")
    monkeypatch.setenv("WEB_BULK_DEBUG", "true")
    monkeypatch.setenv("WEB_BULK_DATABASE_URL", "sqlite+aiosqlite:///./test.db")
    s = Settings()
    assert s.request_timeout_sec == 5.5
    assert s.max_retries == 7
    assert s.debug is True
    assert s.database_url == "sqlite+aiosqlite:///./test.db"


def test_get_settings_caches() -> None:
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2


def test_get_settings_cache_clears() -> None:
    s1 = get_settings()
    get_settings.cache_clear()
    s2 = get_settings()
    assert s1 is not s2
