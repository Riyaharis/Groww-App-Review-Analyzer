"""
Phase 3 — Quote Selector.

Picks the most descriptive supporting_review.text from each of the top-N
themes (ranked by review_count), strips any residual PII, and truncates to
at most 40 words per quote.

Public API
----------
select_quotes(themes, n=3) → list[str]
"""

from __future__ import annotations

import logging
from datetime import date

from phase1_data_ingestion.models import Review
from phase1_data_ingestion.validators import strip_pii
from phase2_theme_analysis.models import Theme

logger = logging.getLogger(__name__)

_MAX_QUOTE_WORDS = 40


# ── Helpers ───────────────────────────────────────────────────────────────────


def _truncate_quote(text: str) -> str:
    """Trim *text* to at most _MAX_QUOTE_WORDS words; append '…' if trimmed."""
    words = text.split()
    if len(words) <= _MAX_QUOTE_WORDS:
        return text
    return " ".join(words[:_MAX_QUOTE_WORDS]) + "..."


def _best_supporting_text(theme: Theme) -> str | None:
    """
    Return the text of the most word-rich supporting_review in *theme*.
    Returns None if the theme has no supporting_reviews.
    """
    if not theme.supporting_reviews:
        return None
    return max(theme.supporting_reviews, key=lambda sr: len(sr.text.split())).text


def _clean_quote(raw_text: str) -> str:
    """Strip PII from *raw_text* and truncate to _MAX_QUOTE_WORDS words."""
    dummy = Review(rating=3, text=raw_text, date=date.today(), source="playstore")
    cleaned = strip_pii(dummy).text
    return _truncate_quote(cleaned)


# ── Public API ────────────────────────────────────────────────────────────────


def select_quotes(themes: list[Theme], n: int = 3) -> list[str]:
    """
    Pick up to *n* PII-free, ≤40-word quotes from the top *n* themes.

    Themes are ranked by ``review_count`` descending (highest volume first).
    One quote is selected per theme — the longest supporting_review text
    (most descriptive).

    Parameters
    ----------
    themes : list[Theme] — themes from Phase 2 (review_count populated)
    n      : max number of quotes to return (default 3)

    Returns
    -------
    list[str] — may be fewer than *n* if fewer themes have supporting_reviews
    """
    sorted_themes = sorted(themes, key=lambda t: t.review_count, reverse=True)
    top_themes = sorted_themes[:n]

    quotes: list[str] = []
    for theme in top_themes:
        raw = _best_supporting_text(theme)
        if raw is None:
            logger.warning("Theme %s has no supporting_reviews — skipping quote", theme.id)
            continue
        quotes.append(_clean_quote(raw))
        logger.debug("Selected quote for theme %s: %.60s", theme.id, quotes[-1])

    return quotes
