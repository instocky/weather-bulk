"""Tests for ORM and DTO models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models.city_dto import CityDTO
from app.models.city_orm import CityORM


def test_city_orm_table_name() -> None:
    assert CityORM.__tablename__ == "cities"


def test_city_orm_required_columns() -> None:
    columns = {c.name for c in CityORM.__table__.columns}
    assert {"id", "slug", "name_ru", "country", "lat", "lon", "tz"} <= columns


def test_city_dto_valid() -> None:
    dto = CityDTO(
        slug="moskva",
        name_ru="Москва",
        country="RU",
        lat=55.7558,
        lon=37.6173,
        tz="Europe/Moscow",
    )
    assert dto.slug == "moskva"
    assert dto.lat == 55.7558


def test_city_dto_rejects_bad_lat() -> None:
    with pytest.raises(ValidationError):
        CityDTO(
            slug="x",
            name_ru="X",
            country="RU",
            lat=200.0,  # out of range
            lon=0.0,
            tz="UTC",
        )


def test_city_dto_rejects_bad_country_len() -> None:
    with pytest.raises(ValidationError):
        CityDTO(
            slug="x",
            name_ru="X",
            country="RUS",  # too long (must be 2)
            lat=0.0,
            lon=0.0,
            tz="UTC",
        )


def test_city_dto_from_orm() -> None:
    orm = CityORM(
        slug="kazan",
        name_ru="Казань",
        country="RU",
        lat=55.8304,
        lon=49.0661,
        tz="Europe/Moscow",
    )
    dto = CityDTO.model_validate(orm)
    assert dto.slug == "kazan"
    assert dto.name_ru == "Казань"


def test_city_dto_is_frozen() -> None:
    dto = CityDTO(
        slug="x",
        name_ru="X",
        country="RU",
        lat=0.0,
        lon=0.0,
        tz="UTC",
    )
    with pytest.raises(ValidationError):
        dto.slug = "y"  # type: ignore[misc]
