"""Async city repository — read-only access to the `cities` table."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.city_dto import CityDTO
from app.models.city_orm import CityORM
from app.services.errors import CityNotFoundError


class CityRepository:
    """Read-only repository. All methods take a session explicitly so the
    caller controls the transaction boundary (caller is responsible for
    commit/rollback).
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_cities(self) -> Sequence[CityDTO]:
        """Return all cities ordered by name_ru."""
        stmt = select(CityORM).order_by(CityORM.name_ru)
        result = await self._session.scalars(stmt)
        return [CityDTO.model_validate(row) for row in result.all()]

    async def get_by_slug(self, slug: str) -> CityDTO:
        """Return one city by slug. Raises `CityNotFoundError` if missing."""
        stmt = select(CityORM).where(CityORM.slug == slug)
        row = await self._session.scalar(stmt)
        if row is None:
            raise CityNotFoundError(slug)
        return CityDTO.model_validate(row)
