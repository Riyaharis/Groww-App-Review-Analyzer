"""
Phase 6 — Pipeline routes.

POST /api/run        — upload CSV/JSON, start pipeline in background, return run_id
POST /api/scrape     — fetch Play Store reviews and start pipeline
GET  /api/status/{run_id} — poll run progress
POST /api/send-email — trigger email send for a completed run
"""

from __future__ import annotations

import asyncio
import json
import logging
import tempfile
import uuid
from datetime import date
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse

from phase5_integration.config import PipelineConfig
from phase5_integration.pipeline import run_pipeline
from phase4_email_delivery.email_sender import send_email, save_draft
from phase4_email_delivery.email_drafter import draft_email
from phase1_data_ingestion.ingestion import load_reviews
from phase1_data_ingestion.validators import apply_all_filters
from phase2_theme_analysis.theme_generator import generate_themes
from phase2_theme_analysis.theme_grouper import assign_themes
from phase3_note_generation.quote_selector import select_quotes
from phase3_note_generation.action_generator import generate_actions
from phase3_note_generation.note_builder import build_note, word_count

from phase6_frontend.api.schemas import (
    RunResponse,
    StatusResponse,
    SendEmailRequest,
    SendEmailResponse,
    ScrapeRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory run state keyed by run_id (UUID4)
_RUNS: dict[str, dict[str, Any]] = {}

_RUNS_OUTPUT_DIR = Path("output/runs")


def _pipeline_result_to_run_response(run_id: str, result, week_ending: str) -> dict:
    """Convert a PipelineResult to a RunResponse dict."""
    themes_out = []
    for theme in result.themes:
        supporting = [
            {"rating": sr.rating, "text": sr.text}
            for sr in theme.supporting_reviews
        ]
        themes_out.append({
            "id": theme.id,
            "label": theme.label,
            "description": theme.description,
            "review_count": theme.review_count,
            "supporting_reviews": supporting,
        })

    note_path = str(result.note_path)
    try:
        note_md = Path(note_path).read_text(encoding="utf-8")
    except Exception:
        note_md = ""

    return {
        "run_id": run_id,
        "week_ending": week_ending,
        "review_count": result.review_count,
        "themes": themes_out,
        "note_md": note_md,
        "note_path": note_path,
        "word_count": result.word_count,
    }


def _persist_run(run_id: str, run_dict: dict) -> None:
    """Persist run state to output/runs/{run_id}.json."""
    try:
        _RUNS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_path = _RUNS_OUTPUT_DIR / f"{run_id}.json"
        out_path.write_text(json.dumps(run_dict, indent=2), encoding="utf-8")
    except Exception as exc:
        logger.warning("Failed to persist run %s: %s", run_id, exc)


def _run_pipeline_thread(run_id: str, reviews_path: str, weeks: int, week_ending: date) -> None:
    """Execute the pipeline synchronously with per-phase progress updates."""
    def _progress(pct: int):
        _RUNS[run_id]["progress_pct"] = pct

    try:
        config = PipelineConfig.from_env()
        config.review_weeks = weeks

        # Phase 1 — Ingestion & PII filtering (25 → 35%)
        _progress(25)
        raw_reviews = load_reviews(Path(reviews_path))
        reviews = apply_all_filters(raw_reviews, weeks=weeks)
        logger.info("[Phase 1] %d reviews ready (from %d raw)", len(reviews), len(raw_reviews))

        # Phase 2a — Theme generation (35 → 55%)
        _progress(35)
        themes = generate_themes(reviews, model=config.groq_model)
        logger.info("[Phase 2] %d themes identified", len(themes))

        # Phase 2b — Theme assignment (55 → 70%)
        _progress(55)
        assign_themes(reviews, themes, model=config.groq_model)
        logger.info("[Phase 2] Reviews assigned to themes")

        # Phase 3 — Note generation (70 → 82%)
        _progress(70)
        quotes = select_quotes(themes)
        actions = generate_actions(themes, model=config.groq_model)
        note = build_note(themes, quotes, actions, week_ending=week_ending, output_dir=config.notes_dir)
        note_path = config.notes_dir / f"pulse_{week_ending}.md"
        note_words = word_count(note)
        logger.info("[Phase 3] Note written (%d words)", note_words)

        # Phase 4 — Email draft (82 → 90%)
        _progress(82)
        msg = draft_email(note, week_ending=week_ending)
        draft_path = config.emails_dir / f"pulse_{week_ending}.eml"
        save_draft(msg, path=draft_path)
        logger.info("[Phase 4] Draft saved to %s", draft_path)

        _progress(90)

        from dataclasses import dataclass
        from phase5_integration.pipeline import PipelineResult
        result = PipelineResult(
            themes=themes,
            note_path=note_path,
            email_draft_path=draft_path,
            word_count=note_words,
            review_count=len(reviews),
        )

        week_ending_str = week_ending.isoformat()
        run_response_dict = _pipeline_result_to_run_response(run_id, result, week_ending_str)

        _RUNS[run_id].update({
            "status": "done",
            "progress_pct": 100,
            "result": run_response_dict,
            "draft_path": str(draft_path),
        })

        _persist_run(run_id, _RUNS[run_id])

    except Exception as exc:
        logger.error("Pipeline run %s failed: %s", run_id, exc, exc_info=True)
        _RUNS[run_id].update({
            "status": "error",
            "progress_pct": 0,
            "error": str(exc),
        })
        _persist_run(run_id, _RUNS[run_id])
    finally:
        try:
            Path(reviews_path).unlink(missing_ok=True)
        except Exception:
            pass


@router.post("/scrape", status_code=202)
async def scrape_and_run(body: ScrapeRequest) -> JSONResponse:
    """
    Fetch reviews from Google Play Store and start the analysis pipeline.

    Returns 202 immediately with a run_id; poll GET /api/status/{run_id} for progress.
    """
    from phase1_data_ingestion.scraper import fetch_playstore_reviews, save_reviews

    run_id = str(uuid.uuid4())
    week_ending = date.today()

    _RUNS[run_id] = {
        "status": "running",
        "progress_pct": 0,
        "result": None,
        "error": None,
        "draft_path": None,
        "source": "playstore",
    }

    weeks = body.weeks or 10
    count = body.count or 5000
    country = body.country or "in"

    async def _background():
        try:
            _RUNS[run_id]["progress_pct"] = 5
            reviews = await asyncio.to_thread(
                fetch_playstore_reviews, count=count, country=country
            )
            saved_path = await asyncio.to_thread(save_reviews, reviews)
            await asyncio.to_thread(
                _run_pipeline_thread, run_id, str(saved_path), weeks, week_ending
            )
        except Exception as exc:
            logger.error("Scrape+run %s failed: %s", run_id, exc, exc_info=True)
            _RUNS[run_id].update({"status": "error", "error": str(exc)})
            _persist_run(run_id, _RUNS[run_id])

    asyncio.create_task(_background())

    return JSONResponse(
        status_code=202,
        content={"run_id": run_id, "status": "running"},
    )


@router.post("/run", status_code=202)
async def start_run(
    file: UploadFile = File(...),
    weeks: int = Form(10),
) -> JSONResponse:
    """
    Accept an uploaded CSV or JSON reviews file and start the pipeline.
    """
    filename = file.filename or ""
    suffix = Path(filename).suffix.lower()
    if suffix not in {".csv", ".json"}:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported file type '{suffix}'. Only .csv and .json are accepted.",
        )

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    run_id = str(uuid.uuid4())
    week_ending = date.today()

    _RUNS[run_id] = {
        "status": "running",
        "progress_pct": 0,
        "result": None,
        "error": None,
        "draft_path": None,
    }

    asyncio.create_task(
        asyncio.to_thread(_run_pipeline_thread, run_id, tmp_path, weeks, week_ending)
    )

    return JSONResponse(
        status_code=202,
        content={"run_id": run_id, "status": "running"},
    )


@router.get("/status/{run_id}")
async def get_status(run_id: str) -> StatusResponse:
    """Poll the status of a pipeline run."""
    run = _RUNS.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")

    result_obj = None
    if run.get("result") is not None:
        result_obj = RunResponse(**run["result"])

    return StatusResponse(
        run_id=run_id,
        status=run["status"],
        progress_pct=run["progress_pct"],
        result=result_obj,
        error=run.get("error"),
    )


@router.post("/send-email")
async def send_email_endpoint(body: SendEmailRequest) -> SendEmailResponse:
    """
    Trigger email send for a completed run.
    """
    run = _RUNS.get(body.run_id)
    if run is None:
        # Try loading from persisted file (run exists but backend was restarted)
        persisted = _RUNS_OUTPUT_DIR / f"{body.run_id}.json"
        if persisted.exists():
            try:
                run = json.loads(persisted.read_text(encoding="utf-8"))
                _RUNS[body.run_id] = run  # restore into memory
            except Exception:
                pass
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run '{body.run_id}' not found.")

    if run["status"] != "done":
        raise HTTPException(
            status_code=409,
            detail=f"Run '{body.run_id}' is not done (status: {run['status']}).",
        )

    draft_path = run.get("draft_path", "")
    result = run.get("result", {})

    note_md = result.get("note_md", "")
    week_ending_str = result.get("week_ending", date.today().isoformat())
    try:
        week_ending_date = date.fromisoformat(week_ending_str)
    except ValueError:
        week_ending_date = date.today()

    try:
        msg = draft_email(note_md, week_ending=week_ending_date)
        if body.recipient_override:
            msg.replace_header("To", body.recipient_override)
        send_email(msg)
        return SendEmailResponse(status="sent", draft_path=draft_path)
    except Exception as exc:
        logger.warning("SMTP send failed for run %s: %s", body.run_id, exc)
        return SendEmailResponse(status="draft_saved", draft_path=draft_path)
