"""Domain-level exceptions.

Per convention: errors live in `services/errors.py`, not scattered
through `clients/` or `api/`. They are caught at the API boundary and
rendered to user-friendly HTTP responses.
"""

from __future__ import annotations


class WeatherAppError(Exception):
    """Base for all app-level errors."""


class CityNotFoundError(WeatherAppError):
    """Raised when a city slug is not in the repository."""

    def __init__(self, slug: str) -> None:
        self.slug = slug
        super().__init__(f"City not found: {slug!r}")


class UpstreamUnavailableError(WeatherAppError):
    """Raised when Open-Meteo is unreachable or returns 5xx after retries."""

    def __init__(self, source: str, reason: str) -> None:
        self.source = source
        self.reason = reason
        super().__init__(f"Upstream {source} unavailable: {reason}")
