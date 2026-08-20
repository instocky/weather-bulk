"""Reference city list seeded into SQLite on first startup.

Coordinates from Open-Meteo geocoding examples / public city databases.
`tz` is the IANA timezone Open-Meteo should use for forecasts.

To add or remove cities, edit this list. Existing rows are not
overwritten on restart — re-seeding is manual.
"""

from __future__ import annotations

CITIES_SEED: list[dict[str, str | float]] = [
    {
        "slug": "moskva",
        "name_ru": "Москва",
        "country": "RU",
        "lat": 55.7558,
        "lon": 37.6173,
        "tz": "Europe/Moscow",
    },
    {
        "slug": "sankt-peterburg",
        "name_ru": "Санкт-Петербург",
        "country": "RU",
        "lat": 59.9343,
        "lon": 30.3351,
        "tz": "Europe/Moscow",
    },
    {
        "slug": "kazan",
        "name_ru": "Казань",
        "country": "RU",
        "lat": 55.8304,
        "lon": 49.0661,
        "tz": "Europe/Moscow",
    },
    {
        "slug": "novosibirsk",
        "name_ru": "Новосибирск",
        "country": "RU",
        "lat": 55.0084,
        "lon": 82.9357,
        "tz": "Asia/Novosibirsk",
    },
    {
        "slug": "ekaterinburg",
        "name_ru": "Екатеринбург",
        "country": "RU",
        "lat": 56.8389,
        "lon": 60.6057,
        "tz": "Asia/Yekaterinburg",
    },
]
