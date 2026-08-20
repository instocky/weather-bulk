"""Tests for `app.services.errors`."""

from __future__ import annotations

import pytest

from app.services.errors import (
    CityNotFoundError,
    UpstreamUnavailableError,
    WeatherAppError,
)


def test_city_not_found_carries_slug() -> None:
    err = CityNotFoundError("moskva")
    assert err.slug == "moskva"
    assert "moskva" in str(err)
    assert isinstance(err, WeatherAppError)


def test_upstream_unavailable_carries_source() -> None:
    err = UpstreamUnavailableError(source="open-meteo", reason="timeout")
    assert err.source == "open-meteo"
    assert err.reason == "timeout"
    assert "open-meteo" in str(err)
    assert "timeout" in str(err)
    assert isinstance(err, WeatherAppError)


def test_app_error_is_exception() -> None:
    with pytest.raises(WeatherAppError):
        raise CityNotFoundError("x")
