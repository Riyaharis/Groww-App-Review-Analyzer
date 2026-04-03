"""
Phase 3 — Note Builder.

Assembles the weekly Markdown one-pager from themes, quotes, and actions.
Enforces a hard ≤250-word cap:
  Pass 1 — truncate each action string to 10 words
  Pass 2 — truncate each theme description to 10 words
  Pass 3 — hard word-level clip of the entire note (last resort)

Saves the final note to output/notes/pulse_YYYY-MM-DD.md.

Public API
----------
build_note(themes, quotes, actions, week_ending=None, output_dir=None) → str
word_count(text) → int
"""

from __future__ import annotations

import dataclasses
import logging
from datetime import date
from pathlib import Path

from phase2_theme_analysis.models import Theme

logger = logging.getLogger(__name__)

_NOTE_MAX_WORDS = 250
_DEFAULT_OUTPUT_DIR = Path("output/notes")
_MAX_ACTION_WORDS = 10     # word budget per action during pass-1 truncation
_MAX_DESC_WORDS = 10       # word budget per description during pass-2 truncation


# ── Helpers ───────────────────────────────────────────────────────────────────


def word_count(text: str) -> int:
    """Return the number of whitespace-separated words in *text*."""
    return len(text.split())


def _truncate_text(text: str, max_words: int) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]) + "..."


def _assemble(
    themes: list[Theme],
    quotes: list[str],
    actions: list[str],
    week_ending: date,
) -> str:
    """Render the note template with the supplied data."""
    top_themes = sorted(themes, key=lambda t: t.review_count, reverse=True)[:3]

    theme_lines = "\n".join(
        f"{i + 1}. **{t.label}** — {t.review_count} reviews"
        for i, t in enumerate(top_themes)
    )
    quote_lines = "\n".join(f'> "{q}"' for q in quotes)
    action_lines = "\n".join(f"- {a}" for a in actions)

    return (
        f"## Weekly App Pulse — {week_ending}\n\n"
        f"### Top Themes\n{theme_lines}\n\n"
        f"### What Users Are Saying\n{quote_lines}\n\n"
        f"### 3 Things to Consider\n{action_lines}"
    )


# ── Public API ────────────────────────────────────────────────────────────────


def build_note(
    themes: list[Theme],
    quotes: list[str],
    actions: list[str],
    week_ending: date | None = None,
    output_dir: Path | None = None,
) -> str:
    """
    Assemble the weekly Markdown note and save it to *output_dir*.

    Parameters
    ----------
    themes      : list[Theme] — Phase 2 themes (review_count populated)
    quotes      : list[str]  — from select_quotes (already PII-stripped)
    actions     : list[str]  — from generate_actions (exactly 3)
    week_ending : date for the note header; defaults to today
    output_dir  : directory to write the .md file; defaults to output/notes/

    Returns
    -------
    str — the assembled Markdown note (≤250 words)

    Side-effect
    -----------
    Writes ``pulse_{week_ending}.md`` to *output_dir*.
    """
    if week_ending is None:
        week_ending = date.today()
    if output_dir is None:
        output_dir = _DEFAULT_OUTPUT_DIR

    note = _assemble(themes, quotes, actions, week_ending)

    # ── Pass 1: truncate action strings ───────────────────────────────────────
    if word_count(note) > _NOTE_MAX_WORDS:
        logger.warning(
            "Note is %d words (> %d). Truncating action strings.",
            word_count(note), _NOTE_MAX_WORDS,
        )
        actions = [_truncate_text(a, _MAX_ACTION_WORDS) for a in actions]
        note = _assemble(themes, quotes, actions, week_ending)

    # ── Pass 2: truncate theme descriptions ───────────────────────────────────
    if word_count(note) > _NOTE_MAX_WORDS:
        logger.warning(
            "Note is still %d words. Truncating theme descriptions.",
            word_count(note),
        )
        themes = [
            dataclasses.replace(t, description=_truncate_text(t.description, _MAX_DESC_WORDS))
            for t in themes
        ]
        note = _assemble(themes, quotes, actions, week_ending)

    # ── Pass 3: hard word-level clip (last resort) ────────────────────────────
    if word_count(note) > _NOTE_MAX_WORDS:
        logger.warning(
            "Hard-clipping note to %d words.", _NOTE_MAX_WORDS
        )
        note = _truncate_text(note, _NOTE_MAX_WORDS)

    # ── Save to file ──────────────────────────────────────────────────────────
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"pulse_{week_ending}.md"
    path.write_text(note, encoding="utf-8")
    logger.info("Note saved to %s (%d words)", path, word_count(note))

    return note
