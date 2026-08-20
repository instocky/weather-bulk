"""Tests for `app.data.cities_seed`."""

from __future__ import annotations

from app.data.cities_seed import CITIES_SEED


def test_seed_has_at_least_three_cities() -> None:
    """Small MVP — we just need a few cities to demo the app."""
    assert len(CITIES_SEED) >= 3


def test_every_seed_entry_has_required_fields() -> None:
    required = {"slug", "name_ru", "country", "lat", "lon", "tz"}
    for row in CITIES_SEED:
        missing = required - row.keys()
        assert not missing, f"City {row.get('slug', '?')!r} missing fields: {missing}"


def test_slugs_are_unique() -> None:
    slugs = [row["slug"] for row in CITIES_SEED]
    assert len(slugs) == len(set(slugs)), f"Duplicate slugs: {slugs}"


def test_coordinates_are_in_valid_range() -> None:
    for row in CITIES_SEED:
        lat = row["lat"]
        lon = row["lon"]
        assert isinstance(lat, float) and isinstance(lon, float), row
        assert -90.0 <= lat <= 90.0, row
        assert -180.0 <= lon <= 180.0, row


def test_moscow_is_in_seed() -> None:
    """Sanity check — we promised Москва in the spec."""
    slugs = [row["slug"] for row in CITIES_SEED]
    assert "moskva" in slugs
