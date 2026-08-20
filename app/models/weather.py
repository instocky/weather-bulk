"""Pydantic DTOs for weather data (current + forecast).

These are the post-parse, app-internal shapes. The raw Open-Meteo JSON
is transformed in `app.clients.open_meteo.OpenMeteoClient.get_forecast`
to a `ForecastReport` instance.

`weather_code` is a WMO code (0-99). Mapping to a human label is a
render concern (template or service), not a model concern.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class CurrentWeather(BaseModel):
    """Snapshot at the time Open-Meteo sampled the forecast run."""

    model_config = ConfigDict(frozen=True)

    time: datetime
    temperature_2m: float = Field(description="Air temperature at 2m, °C")
    weather_code: int = Field(ge=0, le=99)
    wind_speed_10m: float = Field(ge=0.0, description="Wind speed at 10m, km/h")


class HourlySlot(BaseModel):
    """One hour of forecast."""

    model_config = ConfigDict(frozen=True)

    time: datetime
    temperature_2m: float
    weather_code: int = Field(ge=0, le=99)


class DailySlot(BaseModel):
    """One calendar day of forecast (max/min over the day)."""

    model_config = ConfigDict(frozen=True)

    date: date
    weather_code: int = Field(ge=0, le=99)
    temperature_2m_max: float
    temperature_2m_min: float


class ForecastReport(BaseModel):
    """Combined report for one location: current + next 24h + next N days."""

    model_config = ConfigDict(frozen=True)

    timezone: str
    current: CurrentWeather
    hourly_24h: list[HourlySlot]
    daily_5d: list[DailySlot]
