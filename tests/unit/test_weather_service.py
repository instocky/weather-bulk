"""Tests for `app.services.weather_service.WeatherService`."""

from __future__ import annotations

from datetime import date, datetime
from unittest.mock import AsyncMock

import pytest

from app.clients.open_meteo import OpenMeteoClient
from app.models.city_dto import CityDTO
from app.models.weather import CurrentWeather, DailySlot, ForecastReport, HourlySlot
from app.services.city_repository import CityRepository
from app.services.errors import CityNotFoundError, UpstreamUnavailableError
from app.services.weather_service import WeatherService


def _make_report() -> ForecastReport:
    return ForecastReport(
        timezone="Europe/Moscow",
        current=CurrentWeather(
            time=datetime(2026, 8, 20, 13, 0),
            temperature_2m=22.5,
            weather_code=3,
            wind_speed_10m=5.4,
        ),
        hourly_24h=[
            HourlySlot(time=datetime(2026, 8, 20, h, 0), temperature_2m=20.0 + h * 0.1, weather_code=3)
            for h in range(24)
        ],
        daily_5d=[
            DailySlot(
                date=date(2026, 8, 20 + i),
                weather_code=3,
                temperature_2m_max=25.0,
                temperature_2m_min=15.0,
            )
            for i in range(5)
        ],
    )


@pytest.fixture
def repo_mock() -> AsyncMock:
    repo = AsyncMock(spec=CityRepository)
    return repo


@pytest.fixture
def client_mock() -> AsyncMock:
    client = AsyncMock(spec=OpenMeteoClient)
    return client


@pytest.fixture
def service(repo_mock: AsyncMock, client_mock: AsyncMock) -> WeatherService:
    return WeatherService(city_repo=repo_mock, client=client_mock)


@pytest.mark.asyncio
async def test_get_forecast_calls_repo_then_client(
    service: WeatherService, repo_mock: AsyncMock, client_mock: AsyncMock
) -> None:
    city = CityDTO(
        slug="moskva",
        name_ru="Москва",
        country="RU",
        lat=55.7558,
        lon=37.6173,
        tz="Europe/Moscow",
    )
    report = _make_report()
    repo_mock.get_by_slug.return_value = city
    client_mock.get_forecast.return_value = report

    out_city, out_report = await service.get_forecast_for_city("moskva")

    assert out_city is city
    assert out_report is report
    repo_mock.get_by_slug.assert_awaited_once_with("moskva")
    client_mock.get_forecast.assert_awaited_once_with(
        lat=55.7558, lon=37.6173, timezone_name="Europe/Moscow"
    )


@pytest.mark.asyncio
async def test_get_forecast_propagates_city_not_found(
    service: WeatherService, repo_mock: AsyncMock, client_mock: AsyncMock
) -> None:
    repo_mock.get_by_slug.side_effect = CityNotFoundError("atlantis")

    with pytest.raises(CityNotFoundError) as exc_info:
        await service.get_forecast_for_city("atlantis")
    assert exc_info.value.slug == "atlantis"
    client_mock.get_forecast.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_forecast_propagates_upstream_error(
    service: WeatherService, repo_mock: AsyncMock, client_mock: AsyncMock
) -> None:
    repo_mock.get_by_slug.return_value = CityDTO(
        slug="moskva",
        name_ru="Москва",
        country="RU",
        lat=55.7558,
        lon=37.6173,
        tz="Europe/Moscow",
    )
    client_mock.get_forecast.side_effect = UpstreamUnavailableError(
        "open-meteo", "HTTP 503"
    )

    with pytest.raises(UpstreamUnavailableError):
        await service.get_forecast_for_city("moskva")
