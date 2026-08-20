"""Application settings (pydantic-settings).

Per `conventions/python/CONVENTIONS.md` §5: no scattered `os.getenv` —
single `Settings` class lives here.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Reads from env / .env (prefix `WEB_BULK_`)."""

    model_config = SettingsConfigDict(
        env_prefix="WEB_BULK_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- HTTP client (Open-Meteo) -------------------------------------------
    open_meteo_base_url: str = "https://api.open-meteo.com/v1"
    open_meteo_geocoding_url: str = "https://geocoding-api.open-meteo.com/v1"
    request_timeout_sec: float = 10.0
    max_retries: int = 3

    # --- Database ------------------------------------------------------------
    database_url: str = "sqlite+aiosqlite:///./web_bulk.db"

    # --- App -----------------------------------------------------------------
    app_name: str = "web-bulk"
    debug: bool = False

    # --- Templates -----------------------------------------------------------
    templates_dir: Path = Field(default=Path(__file__).parent / "templates")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance.

    Use this as a FastAPI dependency so tests can override via
    `app.dependency_overrides[get_settings] = ...`.
    """
    return Settings()
