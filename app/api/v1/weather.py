"""Weather routes — list cities, show one city's weather.

Templates live in `app/templates/`. The route handlers stay thin:
they depend on `WeatherService` (injected) and render templates.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.city_repository import CityRepository
from app.services.errors import CityNotFoundError, UpstreamUnavailableError
from app.services.weather_service import WeatherService

router = APIRouter(tags=["weather"])


# --- Dependencies ---------------------------------------------------------


async def get_db_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Yield a DB session from app.state. Rolls back on exception; closes on exit."""
    factory = request.app.state.db_session_factory
    async with factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


def get_weather_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),  # noqa: B008
) -> WeatherService:
    """Build a `WeatherService` per request, using the shared client."""
    repo = CityRepository(session)
    client = request.app.state.open_meteo_client
    return WeatherService(city_repo=repo, client=client)


# --- Routes ---------------------------------------------------------------


@router.get("/", response_class=HTMLResponse)
async def home(
    request: Request,
    session: AsyncSession = Depends(get_db_session),  # noqa: B008
) -> HTMLResponse:
    """Home page: list of cities (links to weather pages)."""
    repo = CityRepository(session)
    cities = await repo.list_cities()
    templates = request.app.state.templates
    response: HTMLResponse = templates.TemplateResponse(
        request,
        "home.html",
        {"cities": cities, "title": "web-bulk — погода"},
    )
    return response


@router.get("/weather/{slug}", response_class=HTMLResponse)
async def weather_page(
    slug: str,
    request: Request,
    service: WeatherService = Depends(get_weather_service),  # noqa: B008
) -> HTMLResponse:
    """Weather page for a single city."""
    try:
        city, report = await service.get_forecast_for_city(slug)
    except CityNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"Город не найден: {e.slug}") from e
    except UpstreamUnavailableError as e:
        # Render a friendly error page instead of raw 502.
        templates = request.app.state.templates
        error_response: HTMLResponse = templates.TemplateResponse(
            request,
            "error.html",
            {
                "title": "Сервис недоступен",
                "heading": "Погодный сервис временно недоступен",
                "message": str(e),
                "status_code": 502,
            },
            status_code=502,
        )
        return error_response

    templates = request.app.state.templates
    response: HTMLResponse = templates.TemplateResponse(
        request,
        "weather.html",
        {
            "title": f"Погода в {city.name_ru}",
            "city": city,
            "report": report,
        },
    )
    return response
