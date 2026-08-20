"""Tests for `app.clients.open_meteo.OpenMeteoClient`."""

from __future__ import annotations

import httpx
import pytest
import respx
from pytest import MonkeyPatch

from app.clients.open_meteo import OpenMeteoClient, _parse_forecast
from app.config import Settings
from app.models.weather import DailySlot, ForecastReport, HourlySlot
from app.services.errors import UpstreamUnavailableError

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def _sample_payload() -> dict:
    """Minimal but realistic Open-Meteo response with 24h + 5d."""
    return {
        "latitude": 55.75,
        "longitude": 37.62,
        "timezone": "Europe/Moscow",
        "current": {
            "time": "2026-08-20T13:00",
            "temperature_2m": 22.5,
            "weather_code": 3,
            "wind_speed_10m": 5.4,
        },
        "hourly": {
            "time": [f"2026-08-20T{h:02d}:00" for h in range(24)],
            "temperature_2m": [20.0 + h * 0.1 for h in range(24)],
            "weather_code": [3] * 24,
        },
        "daily": {
            "time": ["2026-08-20", "2026-08-21", "2026-08-22", "2026-08-23", "2026-08-24"],
            "weather_code": [3, 1, 2, 3, 61],
            "temperature_2m_max": [25.0, 26.0, 24.0, 22.0, 20.0],
            "temperature_2m_min": [15.0, 16.0, 14.0, 13.0, 12.0],
        },
    }


@pytest.fixture
def settings(monkeypatch: MonkeyPatch) -> Settings:
    """Override env so the test doesn't touch a real DB or .env."""
    monkeypatch.setenv("WEB_BULK_DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("WEB_BULK_DEBUG", "false")
    from app.config import get_settings

    get_settings.cache_clear()
    return get_settings()


@pytest.mark.asyncio
async def test_get_forecast_parses_payload(settings: Settings) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.get(FORECAST_URL).mock(return_value=httpx.Response(200, json=_sample_payload()))

        async with OpenMeteoClient(settings) as client:
            report = await client.get_forecast(lat=55.75, lon=37.62, timezone_name="Europe/Moscow")

    assert isinstance(report, ForecastReport)
    assert report.timezone == "Europe/Moscow"
    assert report.current.temperature_2m == 22.5
    assert report.current.weather_code == 3
    assert len(report.hourly_24h) == 24
    assert all(isinstance(h, HourlySlot) for h in report.hourly_24h)
    assert len(report.daily_5d) == 5
    assert all(isinstance(d, DailySlot) for d in report.daily_5d)
    assert report.daily_5d[0].date.year == 2026


@pytest.mark.asyncio
async def test_get_forecast_sends_expected_params(settings: Settings) -> None:
    with respx.mock(assert_all_called=True) as mock:
        route = mock.get(FORECAST_URL).mock(
            return_value=httpx.Response(200, json=_sample_payload())
        )

        async with OpenMeteoClient(settings) as client:
            await client.get_forecast(
                lat=55.75, lon=37.62, timezone_name="Europe/Moscow", forecast_days=5
            )

    # Inspect the actual request that was made.
    request = route.calls[0].request
    url = str(request.url)
    assert "latitude=55.75" in url
    assert "longitude=37.62" in url
    assert "timezone=Europe%2FMoscow" in url or "timezone=Europe/Moscow" in url
    assert "forecast_days=5" in url
    assert "current=temperature_2m" in url
    assert "hourly=temperature_2m" in url
    assert "daily=weather_code" in url


@pytest.mark.asyncio
async def test_5xx_triggers_retry_then_raises(settings: Settings) -> None:
    """Server returns 503 three times; client raises UpstreamUnavailableError."""
    with respx.mock(assert_all_called=True) as mock:
        mock.get(FORECAST_URL).mock(return_value=httpx.Response(503, text="down"))

        async with OpenMeteoClient(settings) as client:
            with pytest.raises(UpstreamUnavailableError) as exc_info:
                await client.get_forecast(
                    lat=55.75, lon=37.62, timezone_name="Europe/Moscow"
                )
    assert "503" in str(exc_info.value) or "open-meteo" in str(exc_info.value)


@pytest.mark.asyncio
async def test_4xx_does_not_retry(settings: Settings) -> None:
    """400 must fail fast, not retry."""
    with respx.mock(assert_all_called=True) as mock:
        route = mock.get(FORECAST_URL).mock(return_value=httpx.Response(400, text="bad"))

        async with OpenMeteoClient(settings) as client:
            with pytest.raises(UpstreamUnavailableError):
                await client.get_forecast(
                    lat=55.75, lon=37.62, timezone_name="Europe/Moscow"
                )
    assert route.call_count == 1  # no retry on 4xx


@pytest.mark.asyncio
async def test_5xx_retries_until_success(settings: Settings) -> None:
    """Two 503s, then 200 — client should succeed."""
    call_count = 0

    def _side_effect(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            return httpx.Response(503, text="down")
        return httpx.Response(200, json=_sample_payload())

    with respx.mock(assert_all_called=True) as mock:
        mock.get(FORECAST_URL).mock(side_effect=_side_effect)

        async with OpenMeteoClient(settings) as client:
            report = await client.get_forecast(
                lat=55.75, lon=37.62, timezone_name="Europe/Moscow"
            )
    assert call_count == 3
    assert report.current.temperature_2m == 22.5


def test_parse_forecast_handles_full_payload() -> None:
    """Direct unit test of the pure parser (no HTTP)."""
    payload = _sample_payload()
    report = _parse_forecast(payload)

    assert report.current.time.hour == 13
    assert report.current.temperature_2m == 22.5
    assert report.hourly_24h[0].temperature_2m == 20.0
    assert report.hourly_24h[23].temperature_2m == pytest.approx(22.3, abs=0.01)
    assert report.daily_5d[0].temperature_2m_max == 25.0
    assert report.daily_5d[4].weather_code == 61
