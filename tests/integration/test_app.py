"""Smoke test: FastAPI app imports and is wired correctly."""

from __future__ import annotations

from fastapi import FastAPI

from app.main import app, create_app


def test_create_app_returns_fastapi_instance() -> None:
    a = create_app()
    assert isinstance(a, FastAPI)
    assert a.title == "web-bulk"


def test_module_level_app_exists() -> None:
    assert isinstance(app, FastAPI)
    assert app.title == "web-bulk"


def test_app_openapi_metadata() -> None:
    """Without entering the lifespan, we can still check OpenAPI metadata."""
    schema = app.openapi()
    assert schema["info"]["title"] == "web-bulk"
    assert schema["info"]["version"] == "0.1.0"
