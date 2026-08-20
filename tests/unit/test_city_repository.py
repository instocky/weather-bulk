"""Tests for `app.services.city_repository.CityRepository`."""

from __future__ import annotations

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.data.cities_seed import CITIES_SEED
from app.models.city_orm import CityORM
from app.services.city_repository import CityRepository
from app.services.errors import CityNotFoundError


@pytest_asyncio.fixture
async def repo(session: AsyncSession) -> CityRepository:
    return CityRepository(session)


@pytest_asyncio.fixture
async def seeded_session(session: AsyncSession) -> AsyncSession:
    """Insert seed cities into the in-memory DB before the test runs."""
    session.add_all(
        CityORM(
            slug=row["slug"],
            name_ru=row["name_ru"],
            country=row["country"],
            lat=row["lat"],
            lon=row["lon"],
            tz=row["tz"],
        )
        for row in CITIES_SEED
    )
    await session.commit()
    return session


@pytest.mark.asyncio
async def test_list_cities_returns_all(
    seeded_session: AsyncSession, repo: CityRepository
) -> None:
    cities = await repo.list_cities()
    assert len(cities) == len(CITIES_SEED)


@pytest.mark.asyncio
async def test_list_cities_ordered_by_name(
    seeded_session: AsyncSession, repo: CityRepository
) -> None:
    cities = await repo.list_cities()
    names = [c.name_ru for c in cities]
    assert names == sorted(names)


@pytest.mark.asyncio
async def test_get_by_slug_returns_city(
    seeded_session: AsyncSession, repo: CityRepository
) -> None:
    city = await repo.get_by_slug("moskva")
    assert city.slug == "moskva"
    assert city.name_ru == "Москва"
    assert city.lat == 55.7558


@pytest.mark.asyncio
async def test_get_by_slug_raises_on_missing(
    seeded_session: AsyncSession, repo: CityRepository
) -> None:
    with pytest.raises(CityNotFoundError) as exc_info:
        await repo.get_by_slug("atlantis")
    assert exc_info.value.slug == "atlantis"


@pytest.mark.asyncio
async def test_list_cities_empty_when_table_empty(
    session: AsyncSession, repo: CityRepository
) -> None:
    cities = await repo.list_cities()
    assert cities == []
