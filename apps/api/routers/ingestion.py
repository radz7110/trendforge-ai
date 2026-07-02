"""TrendForge AI — Ingestion API router.

Endpoints to trigger and monitor data collection pipelines.
"""

import asyncio
from datetime import datetime

from fastapi import APIRouter, HTTPException

from apps.ingestion.scheduler import COLLECTORS, run_once
from shared.types import CollectorStatus, HealthCheck

# ── Routers ──────────────────────────────────────────────────

router = APIRouter(prefix="/api/v1", tags=["ingestion"])
health_router = APIRouter(tags=["health"])

# In-memory status tracking (survives between requests)
_collector_statuses: dict[str, CollectorStatus] = {
    name: CollectorStatus(name=name) for name in COLLECTORS
}


@health_router.get("/health", response_model=HealthCheck)
async def health_check() -> HealthCheck:
    """Health check endpoint."""
    return HealthCheck(status="ok")


@health_router.get("/api/v1/health", response_model=HealthCheck)
async def health_check_v1() -> HealthCheck:
    """Health check endpoint (v1)."""
    return HealthCheck(status="ok")


@router.post("/ingestion/trigger/{collector}")
async def trigger_collector(collector: str) -> dict:
    """Trigger a one-off data collection run.

    Args:
        collector: Collector name (google_trends, reddit, weather, all).
    """
    if collector != "all" and collector not in COLLECTORS:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown collector: '{collector}'. Options: {list(COLLECTORS)}, all",
        )

    status = _collector_statuses.get(collector, CollectorStatus(name=collector))

    if status.is_running:
        return {
            "status": "already_running",
            "collector": collector,
            "message": f"Collector '{collector}' is already running",
        }

    # Run in background — fire and forget
    async def _run_background() -> None:
        status.is_running = True
        status.last_run_at = datetime.utcnow()
        try:
            count = await run_once(collector)
            status.records_collected += count
            status.last_success_at = datetime.utcnow()
            status.last_error = None
        except Exception as exc:
            status.last_error = str(exc)
        finally:
            status.is_running = False

    asyncio.create_task(_run_background())

    return {
        "status": "triggered",
        "collector": collector,
        "message": f"Collector '{collector}' started",
    }


@router.get("/ingestion/status")
async def get_ingestion_status() -> list[CollectorStatus]:
    """Get the status of all data collectors."""
    return list(_collector_statuses.values())


@router.get("/ingestion/status/{collector}")
async def get_collector_status(collector: str) -> CollectorStatus:
    """Get the status of a specific data collector."""
    if collector not in COLLECTORS:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown collector: '{collector}'",
        )
    return _collector_statuses.get(collector, CollectorStatus(name=collector))
