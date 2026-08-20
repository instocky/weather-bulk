"""Weather service: orchestrates city lookup + Open-Meteo fetch.

This is a thin layer on top of `CityRepository` and `OpenMeteoClient`.
Its only job today is to glue them together and to be the seam where
caching, fan-out (multiple cities), or background refresh will plug in.
"""

from __future__ import annotations

from app.clients.open_meteo import OpenMeteoClient
from app.models.city_dto import CityDTO
from app.models.weather import ForecastReport
from app.services.city_repository import CityRepository


class WeatherService:
    def __init__(self, city_repo: CityRepository, client: OpenMeteoClient) -> None:
        self._cities = city_repo
        self._client = client

    async def get_forecast_for_city(self, slug: str) -> tuple[CityDTO, ForecastReport]:
        """Return `(city, forecast)` for the given slug.

        Raises `CityNotFoundError` (from repo) or `UpstreamUnavailableError`
        (from client) on failure. The route layer maps these to HTTP.
        """
        city = await self._cities.get_by_slug(slug)
        report = await self._client.get_forecast(
            lat=city.lat, lon=city.lon, timezone_name=city.tz
        )
        return city, report
