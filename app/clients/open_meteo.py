"""Async Open-Meteo HTTP client with tenacity retry per conventions.

Per `conventions/python/patterns/retry-budget.md`:
- stop_after_attempt(3) | stop_after_delay(30)  -- total budget, not attempts
- wait_exponential(multiplier=1, min=1, max=10)
- retry only on 5xx, 429, timeouts, connect/protocol errors
- reraise=True — the original exception propagates after budget exhaustion

Per `conventions/python/patterns/httpx-timeouts.md` (web profile):
- Timeout(connect=5, read=10, write=10, pool=5)
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    stop_after_delay,
    wait_exponential,
)

from app.config import Settings
from app.models.weather import CurrentWeather, DailySlot, ForecastReport, HourlySlot
from app.services.errors import UpstreamUnavailableError

logger = logging.getLogger(__name__)


# --- Retry policy (per retry-budget.md) ----------------------------------


def _is_retryable(exc: BaseException) -> bool:
    """Decide which exceptions deserve a retry."""
    if isinstance(exc, httpx.TimeoutException | httpx.ConnectError | httpx.RemoteProtocolError):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        # 5xx: server transient. 429: rate limit (handled by basic backoff for MVP).
        return exc.response.status_code >= 500 or exc.response.status_code == 429
    return False


def _retry_decorator(settings: Settings):
    """Build a per-instance retry decorator from settings."""
    return retry(
        stop=stop_after_attempt(settings.max_retries) | stop_after_delay(30),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception(_is_retryable),
        reraise=True,
    )


# --- Client ---------------------------------------------------------------


class OpenMeteoClient:
    """Async client for the Open-Meteo forecast endpoint.

    The client owns one `httpx.AsyncClient` for its lifetime; call
    `await client.aclose()` (or use `async with`) on shutdown.
    """

    FORECAST_PATH = "/forecast"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        timeout = httpx.Timeout(connect=5, read=settings.request_timeout_sec, write=10, pool=5)
        self._http = httpx.AsyncClient(
            base_url=settings.open_meteo_base_url,
            timeout=timeout,
            headers={"Accept": "application/json", "User-Agent": f"{settings.app_name}/0.1"},
        )
        self._fetch = _retry_decorator(settings)(self._fetch_once)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> OpenMeteoClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.aclose()

    async def get_forecast(
        self,
        *,
        lat: float,
        lon: float,
        timezone_name: str,
        forecast_days: int = 5,
    ) -> ForecastReport:
        """Fetch current + 24h hourly + `forecast_days`-day daily forecast.

        Raises `UpstreamUnavailableError` after the retry budget is exhausted.
        """
        params: dict[str, str | int | float] = {
            "latitude": lat,
            "longitude": lon,
            "timezone": timezone_name,
            "forecast_days": forecast_days,
            "current": "temperature_2m,weather_code,wind_speed_10m",
            "hourly": "temperature_2m,weather_code",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min",
        }
        try:
            payload = await self._fetch(params)
        except httpx.HTTPStatusError as e:
            raise UpstreamUnavailableError(
                "open-meteo", f"HTTP {e.response.status_code}"
            ) from e
        except httpx.TimeoutException as e:
            raise UpstreamUnavailableError("open-meteo", f"timeout: {e}") from e
        except httpx.ConnectError as e:
            raise UpstreamUnavailableError("open-meteo", f"connect: {e}") from e

        return _parse_forecast(payload)

    async def _fetch_once(self, params: dict[str, Any]) -> dict[str, Any]:
        """Single HTTP attempt. Wrapped by the retry decorator."""
        resp = await self._http.get(self.FORECAST_PATH, params=params)
        resp.raise_for_status()
        result: dict[str, Any] = resp.json()
        return result


# --- Parsing --------------------------------------------------------------


def _parse_forecast(payload: dict[str, Any]) -> ForecastReport:
    """Convert the raw Open-Meteo JSON dict to a `ForecastReport`.

    Open-Meteo returns parallel arrays in `hourly` and `daily`; we zip
    them into a list of slot objects. `daily.time` is a date string,
    `hourly.time` and `current.time` are full ISO timestamps.
    """
    current_raw = payload["current"]
    current = CurrentWeather(
        time=datetime.fromisoformat(current_raw["time"]),
        temperature_2m=current_raw["temperature_2m"],
        weather_code=current_raw["weather_code"],
        wind_speed_10m=current_raw["wind_speed_10m"],
    )

    hourly_raw = payload["hourly"]
    hourly_24h = [
        HourlySlot(
            time=datetime.fromisoformat(t),
            temperature_2m=temp,
            weather_code=code,
        )
        for t, temp, code in zip(
            hourly_raw["time"][:24],
            hourly_raw["temperature_2m"][:24],
            hourly_raw["weather_code"][:24],
            strict=True,
        )
    ]

    daily_raw = payload["daily"]
    daily_5d = [
        DailySlot(
            date=date.fromisoformat(d),
            weather_code=code,
            temperature_2m_max=tmax,
            temperature_2m_min=tmin,
        )
        for d, code, tmax, tmin in zip(
            daily_raw["time"][:5],
            daily_raw["weather_code"][:5],
            daily_raw["temperature_2m_max"][:5],
            daily_raw["temperature_2m_min"][:5],
            strict=True,
        )
    ]

    return ForecastReport(
        timezone=payload["timezone"],
        current=current,
        hourly_24h=hourly_24h,
        daily_5d=daily_5d,
    )
