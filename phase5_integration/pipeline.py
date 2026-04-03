"""
Phase 5 — Integration Pipeline.

Orchestrates phases 1–4 into a single callable function and provides a
CLI entry point.

Public API
----------
run_pipeline(config, reviews_path, *, send_email=False, week_ending=None)
    → PipelineResult

CLI
---
python -m phase5_integration.pipeline \\
    --reviews data/raw/groww_reviews.csv \\
    --weeks 10 \\
    --send-email          # optional; omit to only save draft
"""

from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from phase1_data_ingestion.ingestion import load_reviews
from phase1_data_ingestion.validators import apply_all_filters

from phase2_theme_analysis.theme_generator import generate_themes
from phase2_theme_analysis.theme_grouper import assign_themes

from phase3_note_generation.quote_selector import select_quotes
from phase3_note_generation.action_generator import generate_actions
from phase3_note_generation.note_builder import build_note, word_count

from phase4_email_delivery.email_drafter import draft_email
from phase4_email_delivery.email_sender import save_draft
from phase4_email_delivery.email_sender import send_email as _send_email

from phase5_integration.config import PipelineConfig

logger = logging.getLogger(__name__)


# ── Result type ───────────────────────────────────────────────────────────────


@dataclass
class PipelineResult:
    """
    Structured output from a completed pipeline run.

    Attributes
    ----------
    themes           : list[Theme] — themes identified in Phase 2 (review_count populated)
    note_path        : Path        — path to the saved weekly note (.md)
    email_draft_path : Path        — path to the saved email draft (.eml)
    word_count       : int         — word count of the generated note
    review_count     : int         — number of reviews that passed Phase 1 filtering
    """

    themes: list
    note_path: Path
    email_draft_path: Path
    word_count: int
    review_count: int


# ── Public API ────────────────────────────────────────────────────────────────


def run_pipeline(
    config: PipelineConfig,
    reviews_path: Path | str,
    *,
    send_email: bool = False,
    week_ending: date | None = None,
) -> PipelineResult:
    """
    Orchestrate phases 1–4 and return a PipelineResult.

    Parameters
    ----------
    config        : PipelineConfig — tunable settings
    reviews_path  : path to the CSV or JSON review export
    send_email    : if True, send the drafted email via SMTP after saving the draft
    week_ending   : week-ending date for filenames and headers; defaults to today

    Returns
    -------
    PipelineResult

    Raises
    ------
    Any exception from phases 1–4 propagates unchanged.  The CLI wrapper
    catches all exceptions and exits with code 1.
    """
    reviews_path = Path(reviews_path)
    if week_ending is None:
        week_ending = date.today()

    # ── Phase 1: Data Ingestion ───────────────────────────────────────────────
    logger.info("[Phase 1] Loading reviews from %s", reviews_path)
    raw_reviews = load_reviews(reviews_path)
    reviews = apply_all_filters(raw_reviews, weeks=config.review_weeks)
    logger.info("[Phase 1] %d reviews ready for analysis (from %d raw)", len(reviews), len(raw_reviews))

    # ── Phase 2: Theme Analysis ───────────────────────────────────────────────
    logger.info("[Phase 2] Generating themes with Groq…")
    themes = generate_themes(reviews, model=config.groq_model)
    logger.info("[Phase 2] %d themes identified", len(themes))

    assign_themes(reviews, themes, model=config.groq_model)
    logger.info("[Phase 2] Reviews assigned to themes (review_count updated)")

    # ── Phase 3: Note Generation ──────────────────────────────────────────────
    logger.info("[Phase 3] Selecting representative quotes…")
    quotes = select_quotes(themes)

    logger.info("[Phase 3] Generating action ideas with Groq…")
    actions = generate_actions(themes, model=config.groq_model)

    logger.info("[Phase 3] Building weekly note…")
    note = build_note(
        themes, quotes, actions,
        week_ending=week_ending,
        output_dir=config.notes_dir,
    )
    note_path = config.notes_dir / f"pulse_{week_ending}.md"
    note_words = word_count(note)
    logger.info("[Phase 3] Note written to %s (%d words)", note_path, note_words)

    # ── Phase 4: Email Delivery ───────────────────────────────────────────────
    logger.info("[Phase 4] Drafting email…")
    msg = draft_email(note, week_ending=week_ending)

    draft_path = config.emails_dir / f"pulse_{week_ending}.eml"
    save_draft(msg, path=draft_path)
    logger.info("[Phase 4] Draft saved to %s", draft_path)

    if send_email:
        _send_email(msg)
        logger.info("[Phase 4] Email sent to %s", msg["To"])

    return PipelineResult(
        themes=themes,
        note_path=note_path,
        email_draft_path=draft_path,
        word_count=note_words,
        review_count=len(reviews),
    )


# ── CLI entry point ───────────────────────────────────────────────────────────


def main(argv: list[str] | None = None) -> None:
    """
    CLI wrapper around run_pipeline.

    Exits with code 0 on success, 1 on any unrecoverable error.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
    )

    parser = argparse.ArgumentParser(
        prog="python -m phase5_integration.pipeline",
        description="Groww App Reviews — weekly pulse pipeline",
    )
    parser.add_argument(
        "--reviews", required=True,
        help="Path to reviews CSV or JSON file",
    )
    parser.add_argument(
        "--weeks", type=int, default=None,
        help="Review window in weeks (overrides REVIEW_WEEKS env var; default 10)",
    )
    parser.add_argument(
        "--send-email", action="store_true",
        help="Send the drafted email via SMTP after saving a local draft copy",
    )

    args = parser.parse_args(argv)

    config = PipelineConfig.from_env()
    if args.weeks is not None:
        config.review_weeks = args.weeks

    try:
        result = run_pipeline(
            config,
            args.reviews,
            send_email=args.send_email,
        )
        logger.info(
            "Pipeline complete — %d reviews | %d themes | %d words | note: %s",
            result.review_count,
            len(result.themes),
            result.word_count,
            result.note_path,
        )
        sys.exit(0)

    except Exception as exc:  # noqa: BLE001
        logger.error("Pipeline failed: %s", exc, exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
