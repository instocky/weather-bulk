"""Pydantic DTO for a city (used in templates and API responses)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CityDTO(BaseModel):
    """Read-only DTO for a city. Built from `CityORM` or a seed dict."""

    model_config = ConfigDict(from_attributes=True, frozen=True)

    slug: str = Field(min_length=1, max_length=64)
    name_ru: str = Field(min_length=1, max_length=128)
    country: str = Field(min_length=2, max_length=2)
    lat: float = Field(ge=-90.0, le=90.0)
    lon: float = Field(ge=-180.0, le=180.0)
    tz: str = Field(min_length=1, max_length=64)
