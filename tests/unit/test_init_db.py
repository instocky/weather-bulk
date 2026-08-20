"""Tests for `app.db.init_db` — table creation and seed insertion."""

from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    async_sessionmaker,
)

from app.data.cities_seed import CITIES_SEED
from app.db import init_db
from app.models.city_orm import CityORM


@pytest.mark.asyncio
async def test_init_db_creates_table_and_seeds(engine: AsyncEngine) -> None:
    factory = async_sessionmaker(engine, expire_on_commit=False)
    await init_db(engine, factory)

    async with factory() as session:
        rows = (await session.scalars(select(CityORM))).all()
        assert len(rows) == len(CITIES_SEED)


@pytest.mark.asyncio
async def test_init_db_is_idempotent(engine: AsyncEngine) -> None:
    """Calling init_db twice must not double-seed."""
    factory = async_sessionmaker(engine, expire_on_commit=False)
    await init_db(engine, factory)
    await init_db(engine, factory)

    async with factory() as session:
        rows = (await session.scalars(select(CityORM))).all()
        assert len(rows) == len(CITIES_SEED)


@pytest.mark.asyncio
async def test_init_db_preserves_user_changes(engine: AsyncEngine) -> None:
    """If user added a city, init_db must not overwrite it."""
    factory = async_sessionmaker(engine, expire_on_commit=False)
    await init_db(engine, factory)

    # Simulate user adding a city
    async with factory() as session:
        session.add(
            CityORM(
                slug="custom",
                name_ru="Кастомный",
                country="RU",
                lat=0.0,
                lon=0.0,
                tz="UTC",
            )
        )
        await session.commit()

    # Re-run init_db
    await init_db(engine, factory)

    async with factory() as session:
        rows = (await session.scalars(select(CityORM))).all()
        slugs = {r.slug for r in rows}
        assert "custom" in slugs
        assert len(rows) == len(CITIES_SEED) + 1
