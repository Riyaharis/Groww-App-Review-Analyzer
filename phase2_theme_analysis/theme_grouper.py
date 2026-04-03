"""
Phase 2 — Theme Grouper.

Assigns every Review to one of the themes produced by theme_generator.

Strategy: keyword overlap scoring — no LLM calls, runs in milliseconds.
Each review is scored against every theme's label + description by counting
shared words, then assigned to the highest-scoring theme.

Side-effect: updates Theme.review_count on each theme after assignment.
"""

from __future__ import annotations

import logging
import re
from collections import Counter

from phase1_data_ingestion.models import Review

from .models import ReviewWithTheme, Theme

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "i", "me", "my", "the", "a", "an", "and", "or", "but", "in", "on",
    "at", "to", "for", "of", "with", "is", "it", "this", "that", "was",
    "are", "be", "been", "have", "has", "do", "did", "not", "no", "so",
    "app", "groww", "very", "just", "also", "good", "bad", "great",
}


def _words(text: str) -> set[str]:
    """Lowercase word tokens, stopwords removed."""
    return {w for w in re.findall(r"[a-z]+", text.lower()) if w not in _STOPWORDS}


def _best_theme(review_text: str, themes: list[Theme]) -> str:
    """Return the theme_id with the highest keyword overlap for this review."""
    review_words = _words(review_text)
    best_id = themes[0].id
    best_score = -1
    for t in themes:
        theme_words = _words(f"{t.label} {t.description}")
        score = len(review_words & theme_words)
        if score > best_score:
            best_score = score
            best_id = t.id
    return best_id


# ── Public API ────────────────────────────────────────────────────────────────


def assign_themes(
    reviews: list[Review],
    themes: list[Theme],
    model: str | None = None,  # kept for API compatibility, unused
) -> list[ReviewWithTheme]:
    """
    Assign every review in *reviews* to one of *themes* via keyword matching.

    No LLM calls — runs in milliseconds regardless of review count.

    Side-effect: updates ``theme.review_count`` on each Theme in *themes*.
    """
    if not reviews:
        return []

    result = [
        ReviewWithTheme(review=r, theme_id=_best_theme(r.text, themes))
        for r in reviews
    ]

    counts = Counter(rw.theme_id for rw in result)
    for t in themes:
        t.review_count = counts.get(t.id, 0)

    logger.info(
        "assign_themes: %d reviews assigned across %d themes (keyword matching) — %s",
        len(result), len(themes), {t.id: t.review_count for t in themes},
    )
    return result
