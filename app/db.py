"""Async SQLAlchemy engine, session factory, and DB init.

Per `conventions/python/CONVENTIONS.md` §2.1: sqlalchemy[asyncio] + aiosqlite.
No alembic in MVP — `init_db()` does `create_all` + idempotent seed.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def make_engine(settings: Settings) -> AsyncEngine:
    """Create the async engine from settings.

    For SQLite we need `check_same_thread=False` because the connection
    is shared across async tasks by `aiosqlite`.
    """
    kwargs: dict = {"echo": settings.debug}
    if settings.database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_async_engine(settings.database_url, **kwargs)


def make_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db(engine: AsyncEngine, session_factory: async_sessionmaker[AsyncSession]) -> None:
    """Create tables (if missing) and seed reference data if table is empty.

    Idempotent: safe to call on every app startup.
    """
    # Import models so Base.metadata is populated before create_all.
    from app.data.cities_seed import CITIES_SEED
    from app.models.city_orm import CityORM

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        from sqlalchemy import select

        existing = await session.scalar(select(CityORM).limit(1))
        if existing is not None:
            logger.info("init_db: cities already seeded, skipping")
            return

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
        logger.info("init_db: seeded %d cities", len(CITIES_SEED))


@asynccontextmanager
async def session_scope(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """Yield a session and ensure it's closed (does not commit)."""
    async with session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


# Module-level singletons (overridable in tests via get_settings dependency).
_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        _engine = make_engine(get_settings())
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = make_session_factory(get_engine())
    return _session_factory


def reset_for_tests() -> None:
    """Drop module-level singletons. Used by test fixtures to swap settings."""
    global _engine, _session_factory
    _engine = None
    _session_factory = None
