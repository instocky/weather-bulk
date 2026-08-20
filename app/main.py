"""FastAPI app entry point.

Wires up the engine, runs `init_db()` on startup, creates a single
`OpenMeteoClient` for the lifetime of the app, and mounts routers.
Lifespan-managed (no deprecated `@app.on_event`).
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.v1 import health, weather
from app.clients.open_meteo import OpenMeteoClient
from app.config import get_settings
from app.db import get_engine, get_session_factory, init_db
from app.services.weather_codes import weather_label_ru

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """App startup/shutdown: create tables, seed reference data, open client."""
    settings = get_settings()
    engine = get_engine()
    session_factory = get_session_factory()

    logger.info("startup: app=%s db=%s", settings.app_name, settings.database_url)
    await init_db(engine, session_factory)

    client = OpenMeteoClient(settings)
    templates = Jinja2Templates(directory=str(settings.templates_dir))
    templates.env.globals["weather_label_ru"] = weather_label_ru

    app.state.db_session_factory = session_factory
    app.state.open_meteo_client = client
    app.state.templates = templates

    try:
        yield
    finally:
        await client.aclose()
        await engine.dispose()
        logger.info("shutdown: client and engine closed")


def create_app() -> FastAPI:
    """Application factory. Lets tests build isolated app instances."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        debug=settings.debug,
        lifespan=lifespan,
    )
    app.include_router(health.router)
    app.include_router(weather.router)
    static_dir = settings.templates_dir.parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    return app


# Module-level app instance (uvicorn entry: `uvicorn app.main:app`).
app = create_app()
