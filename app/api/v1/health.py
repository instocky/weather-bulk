"""Health endpoint — liveness/readiness check."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe. Returns 200 with a static payload."""
    return {"status": "ok"}
