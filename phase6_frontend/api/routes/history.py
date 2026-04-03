"""
Phase 6 — History routes.

GET /api/history           — list all past runs
GET /api/history/{run_id}  — full result for one past run
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException

from phase6_frontend.api.schemas import HistoryEntry, RunResponse

logger = logging.getLogger(__name__)

router = APIRouter()

_RUNS_OUTPUT_DIR = Path("output/runs")


def _load_all_runs() -> list[dict]:
    """Load all run JSON files from disk."""
    if not _RUNS_OUTPUT_DIR.exists():
        return []

    runs = []
    for json_file in sorted(_RUNS_OUTPUT_DIR.glob("*.json"), reverse=True):
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            runs.append(data)
        except Exception as exc:
            logger.warning("Failed to load run file %s: %s", json_file, exc)

    return runs


@router.get("/history")
async def get_history() -> list[HistoryEntry]:
    """Return a list of past pipeline runs."""
    runs = _load_all_runs()
    entries = []

    for run in runs:
        result = run.get("result")
        if result is None:
            continue

        entries.append(
            HistoryEntry(
                run_id=result.get("run_id", ""),
                week_ending=result.get("week_ending", ""),
                review_count=result.get("review_count", 0),
                theme_count=len(result.get("themes", [])),
                note_path=result.get("note_path", ""),
            )
        )

    return entries


@router.get("/history/{run_id}")
async def get_history_entry(run_id: str) -> RunResponse:
    """Return the full result for a past run."""
    json_file = _RUNS_OUTPUT_DIR / f"{run_id}.json"

    if not json_file.exists():
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")

    try:
        data = json.loads(json_file.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to read run data: {exc}")

    result = data.get("result")
    if result is None:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' has no result.")

    return RunResponse(**result)
