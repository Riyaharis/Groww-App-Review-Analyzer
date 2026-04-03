"""
Phase 6 — Scheduler routes.

GET  /api/scheduler/status   — current scheduler state
POST /api/scheduler/enable   — enable weekly cron job
POST /api/scheduler/disable  — disable weekly cron job
POST /api/scheduler/run-now  — trigger immediate scrape + analysis
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from phase6_frontend.api import scheduler_service
from phase6_frontend.api.schemas import SchedulerStatus, EnableSchedulerRequest

router = APIRouter()


@router.get("/scheduler/status", response_model=SchedulerStatus)
async def scheduler_status() -> SchedulerStatus:
    """Return the current scheduler state."""
    state = scheduler_service.get_status()
    return SchedulerStatus(**{k: state.get(k) for k in SchedulerStatus.model_fields})


@router.post("/scheduler/enable")
async def enable_scheduler(body: EnableSchedulerRequest) -> JSONResponse:
    """Enable the weekly analysis scheduler."""
    scheduler_service.enable(
        day_of_week=body.day_of_week or "mon",
        hour=body.hour if body.hour is not None else 8,
    )
    return JSONResponse(content={"status": "enabled", **scheduler_service.get_status()})


@router.post("/scheduler/disable")
async def disable_scheduler() -> JSONResponse:
    """Disable the weekly analysis scheduler."""
    scheduler_service.disable()
    return JSONResponse(content={"status": "disabled"})


@router.post("/scheduler/run-now")
async def run_now() -> JSONResponse:
    """Trigger an immediate scrape + analysis run."""
    run_id = scheduler_service.run_now()
    return JSONResponse(content={"status": "triggered", "run_id": run_id, "message": "Analysis started in background"})
