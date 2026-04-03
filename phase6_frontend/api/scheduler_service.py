"""
Scheduler service — manages the APScheduler background scheduler for weekly analysis runs.

The job fetches Play Store reviews and runs the full pipeline on them.
"""

from __future__ import annotations

import logging
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)

_scheduler = BackgroundScheduler(timezone="Asia/Kolkata")

_state: dict[str, Any] = {
    "enabled": False,
    "next_run": None,
    "last_run": None,
    "last_status": None,
    "last_run_id": None,
    "schedule_day": "mon",
    "schedule_hour": 8,
}

_JOB_ID = "weekly_analysis"


def _run_weekly_job(run_id: str | None = None) -> None:
    """Fetch Play Store reviews and run the full analysis pipeline."""
    from phase1_data_ingestion.scraper import fetch_playstore_reviews, save_reviews
    from phase6_frontend.api.routes.pipeline import _RUNS, _run_pipeline_thread

    if run_id is None:
        run_id = str(uuid.uuid4())
    week_ending = date.today()

    _state["last_run"] = datetime.now().isoformat()
    _state["last_run_id"] = run_id

    _RUNS[run_id] = {
        "status": "running",
        "progress_pct": 0,
        "result": None,
        "error": None,
        "draft_path": None,
        "source": "scheduler",
    }

    try:
        logger.info("Scheduler: fetching Play Store reviews...")
        reviews = fetch_playstore_reviews(
            count=5000,
            country=_state.get("schedule_country", "in"),
        )
        saved_path = save_reviews(reviews)
        logger.info("Scheduler: saved %d reviews → %s", len(reviews), saved_path)

        _run_pipeline_thread(
            run_id=run_id,
            reviews_path=str(saved_path),
            weeks=_state.get("schedule_weeks", 10),
            week_ending=week_ending,
        )

        _state["last_status"] = _RUNS[run_id]["status"]

    except Exception as exc:
        logger.error("Scheduler job failed: %s", exc, exc_info=True)
        _RUNS[run_id].update({"status": "error", "error": str(exc)})
        _state["last_status"] = "error"

    _update_next_run()


def _update_next_run() -> None:
    job = _scheduler.get_job(_JOB_ID)
    if job and job.next_run_time:
        _state["next_run"] = job.next_run_time.isoformat()
    else:
        _state["next_run"] = None


def start() -> None:
    """Start the APScheduler (called at app startup)."""
    if not _scheduler.running:
        _scheduler.start()
        logger.info("APScheduler started.")


def stop() -> None:
    """Stop the APScheduler (called at app shutdown)."""
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("APScheduler stopped.")


def enable(day_of_week: str = "mon", hour: int = 8) -> None:
    """Add/replace the weekly cron job."""
    _state["schedule_day"] = day_of_week
    _state["schedule_hour"] = hour

    _scheduler.add_job(
        _run_weekly_job,
        CronTrigger(day_of_week=day_of_week, hour=hour, minute=0),
        id=_JOB_ID,
        replace_existing=True,
    )
    _state["enabled"] = True
    _update_next_run()
    logger.info("Scheduler enabled: every %s at %02d:00", day_of_week, hour)


def disable() -> None:
    """Remove the weekly cron job."""
    try:
        _scheduler.remove_job(_JOB_ID)
    except Exception:
        pass
    _state["enabled"] = False
    _state["next_run"] = None
    logger.info("Scheduler disabled.")


def run_now(weeks: int = 10, country: str = "in") -> str:
    """Trigger an immediate scrape + analysis run. Returns the run_id."""
    _state["schedule_weeks"] = weeks
    _state["schedule_country"] = country

    run_id = str(uuid.uuid4())

    import threading
    threading.Thread(target=_run_weekly_job, args=(run_id,), daemon=True).start()

    return run_id


def get_status() -> dict:
    _update_next_run()
    return dict(_state)
