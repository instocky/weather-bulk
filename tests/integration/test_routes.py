"""Integration tests for the FastAPI routes.

Uses the FastAPI `TestClient` and a real in-memory SQLite DB. The
Open-Meteo client is replaced with an `AsyncMock` so no real HTTP
calls are made.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Any
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.templating import Jinja2Templates
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.data.cities_seed import CITIES_SEED
from app.db import Base, init_db, make_session_factory, reset_for_tests
from app.main import create_app
from app.models.weather import CurrentWeather, DailySlot, ForecastReport, HourlySlot
from app.services.errors import UpstreamUnavailableError
from app.services.weather_codes import weather_label_ru

# --- Fixtures -------------------------------------------------------------


@pytest_asyncio.fixture
async def app_engine() -> AsyncIterator[AsyncEngine]:
    """In-memory SQLite engine, shared across the app + test client."""
    eng = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(eng, expire_on_commit=False, class_=AsyncSession)
    await init_db(eng, factory)
    yield eng
    await eng.dispose()


@pytest.fixture
def mock_client() -> AsyncMock:
    """Stand-in for `OpenMeteoClient` that returns a canned forecast."""
    client = AsyncMock()

    async def _get_forecast(
        *, lat: float, lon: float, timezone_name: str, forecast_days: int = 5
    ) -> ForecastReport:
        return ForecastReport(
            timezone=timezone_name,
            current=CurrentWeather(
                time=datetime(2026, 8, 20, 13, 0),
                temperature_2m=22.5,
                weather_code=3,
                wind_speed_10m=5.4,
            ),
            hourly_24h=[
                HourlySlot(
                    time=datetime(2026, 8, 20, h, 0),
                    temperature_2m=20.0 + h * 0.1,
                    weather_code=3,
                )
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

    client.get_forecast.side_effect = _get_forecast
    client.aclose = AsyncMock(return_value=None)
    return client


@pytest.fixture
def client(
    app_engine: AsyncEngine, mock_client: AsyncMock
) -> Iterator[TestClient]:
    """TestClient with real in-memory DB and mocked Open-Meteo client.

    Bypasses the production lifespan — we wire `app.state` by hand so
    tests don't touch the on-disk default DB and don't need a real
    network client.
    """
    reset_for_tests()
    get_settings.cache_clear()
    app: FastAPI = create_app()

    # Replace the production lifespan with a no-op so we can set
    # app.state ourselves before the first request.
    @asynccontextmanager
    async def _noop_lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield

    app.router.lifespan_context = _noop_lifespan

    factory = make_session_factory(app_engine)
    app.state.db_session_factory = factory
    app.state.open_meteo_client = mock_client

    templates = Jinja2Templates(directory=str(get_settings().templates_dir))
    templates.env.globals["weather_label_ru"] = weather_label_ru
    app.state.templates = templates

    with TestClient(app) as c:
        yield c


# --- Tests ----------------------------------------------------------------


def test_health_returns_ok(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_home_lists_seeded_cities(client: TestClient) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.text
    for row in CITIES_SEED:
        assert row["name_ru"] in body
        assert f'/weather/{row["slug"]}' in body


def test_weather_page_renders_city(client: TestClient) -> None:
    resp = client.get("/weather/moskva")
    assert resp.status_code == 200
    body = resp.text
    assert "Москва" in body
    assert "22.5" in body  # current temp
    assert "Пасмурно" in body  # WMO 3 → "Пасмурно"


def test_weather_page_unknown_city_returns_404(client: TestClient) -> None:
    resp = client.get("/weather/atlantis")
    assert resp.status_code == 404
    assert "atlantis" in resp.json()["detail"]


def test_weather_page_upstream_error_renders_friendly_502(
    client: TestClient, mock_client: AsyncMock
) -> None:
    async def _raise(**_kwargs: Any) -> None:
        raise UpstreamUnavailableError("open-meteo", "HTTP 503")

    mock_client.get_forecast.side_effect = _raise
    resp = client.get("/weather/moskva")
    assert resp.status_code == 502
    assert "временно недоступен" in resp.text
