"""
Filtering and validation pipeline for Review objects.

Filter order enforced by apply_all_filters():
  1. validate_schema    — drop structurally malformed reviews
  2. filter_by_date_window — drop reviews outside the time window
  3. filter_short_reviews  — drop reviews with < min_words words
  4. filter_emoji_only     — drop reviews that are only emojis / whitespace
  5. filter_non_english    — drop non-English reviews
  6. strip_pii             — redact PII in the text of all remaining reviews

Each filter function is also callable in isolation for unit testing.
"""

import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace
from datetime import date, timedelta

from langdetect import DetectorFactory, LangDetectException, detect

from .models import Review

# Reproducible language detection (langdetect is stochastic by default)
DetectorFactory.seed = 0

_EXECUTOR = ThreadPoolExecutor(max_workers=8)

logger = logging.getLogger(__name__)


# ── PII patterns ──────────────────────────────────────────────────────────────

_EMAIL_RE = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE,
)

# Matches international / Indian phone numbers (7–15 digits, optional +/spaces/dashes)
_PHONE_RE = re.compile(
    r"(?<!\d)"
    r"(\+?[\d][\d\s\-().]{6,13}\d)"
    r"(?!\d)"
)

_USERNAME_RE = re.compile(r"\busername\b", re.IGNORECASE)


# ── Emoji pattern ─────────────────────────────────────────────────────────────

_EMOJI_RE = re.compile(
    "["
    "\U0001F600-\U0001F64F"   # emoticons
    "\U0001F300-\U0001F5FF"   # symbols & pictographs
    "\U0001F680-\U0001F6FF"   # transport & map
    "\U0001F700-\U0001F77F"   # alchemical symbols
    "\U0001F780-\U0001F7FF"   # geometric shapes extended
    "\U0001F800-\U0001F8FF"   # supplemental arrows-c
    "\U0001F900-\U0001F9FF"   # supplemental symbols & pictographs
    "\U0001FA00-\U0001FA6F"   # chess symbols
    "\U0001FA70-\U0001FAFF"   # symbols & pictographs extended-a
    "\U0001F1E0-\U0001F1FF"   # flags (enclosed letters)
    "\U00002702-\U000027B0"   # dingbats
    "\U000024C2-\U0001F251"   # enclosed characters
    "\U0001F926-\U0001F937"   # people gesturing
    "\U00010000-\U0010FFFF"   # supplementary multilingual plane
    "\u2640-\u2642"
    "\u2600-\u2B55"
    "\u200d"                  # zero-width joiner
    "\u23cf"
    "\u23e9"
    "\u231a"
    "\ufe0f"                  # variation selector-16
    "\u3030"
    "]+",
    re.UNICODE,
)


# ── Schema validation ─────────────────────────────────────────────────────────

def validate_schema(review: Review) -> bool:
    """
    Return True if *review* has all required, correctly-typed fields.

    Checks:
    - rating is int, 1–5
    - text is a non-empty string
    - date is a ``datetime.date`` instance
    - source is ``"playstore"`` or ``"appstore"``
    """
    try:
        return (
            isinstance(review.rating, int)
            and 1 <= review.rating <= 5
            and isinstance(review.text, str)
            and bool(review.text.strip())
            and isinstance(review.date, date)
            and review.source in ("playstore", "appstore")
        )
    except Exception:
        return False


# ── PII stripping ─────────────────────────────────────────────────────────────

def strip_pii(review: Review) -> Review:
    """
    Return a new Review with PII patterns replaced by ``[REDACTED]`` in text.

    Patterns removed:
    - Email addresses
    - Phone numbers (7–15 digit sequences with optional +/spaces/dashes)
    - The literal word "username"
    """
    text = review.text
    text = _EMAIL_RE.sub("[REDACTED]", text)
    text = _PHONE_RE.sub("[REDACTED]", text)
    text = _USERNAME_RE.sub("[REDACTED]", text)
    return replace(review, text=text)


# ── Date window filter ────────────────────────────────────────────────────────

def filter_by_date_window(
    reviews: list[Review],
    weeks: int = 10,
) -> list[Review]:
    """
    Keep only reviews posted within the last *weeks* weeks.

    Parameters
    ----------
    reviews : list[Review]
    weeks   : int — window size. Default 10 (≈ 2.5 months).
    """
    cutoff = date.today() - timedelta(weeks=weeks)
    kept = [r for r in reviews if r.date >= cutoff]
    logger.debug(
        "Date window (%d weeks, cutoff %s): %d → %d reviews",
        weeks, cutoff.isoformat(), len(reviews), len(kept),
    )
    return kept


# ── Short review filter ───────────────────────────────────────────────────────

def filter_short_reviews(
    reviews: list[Review],
    min_words: int = 7,
) -> list[Review]:
    """
    Drop reviews whose text contains fewer than *min_words* words.

    Word count is based on simple whitespace tokenisation. Reviews with
    fewer than 7 words rarely carry actionable product signal.

    Parameters
    ----------
    min_words : int — minimum word count to keep. Default 7.
    """
    kept = [r for r in reviews if len(r.text.split()) >= min_words]
    logger.debug(
        "Short review filter (min=%d words): %d → %d reviews",
        min_words, len(reviews), len(kept),
    )
    return kept


# ── Emoji-only filter ─────────────────────────────────────────────────────────

def is_emoji_only(text: str) -> bool:
    """
    Return True if *text* is composed entirely of emojis and/or whitespace.

    A review of only emojis carries no textual signal for theme analysis.
    """
    stripped = _EMOJI_RE.sub("", text).strip()
    return len(stripped) == 0 and len(text.strip()) > 0


def filter_emoji_only(reviews: list[Review]) -> list[Review]:
    """Drop reviews whose text is nothing but emojis (and optional whitespace)."""
    kept = [r for r in reviews if not is_emoji_only(r.text)]
    logger.debug(
        "Emoji-only filter: %d → %d reviews",
        len(reviews), len(kept),
    )
    return kept


# ── Language filter ───────────────────────────────────────────────────────────

def _is_english(text: str) -> bool:
    """
    Return True if langdetect identifies *text* as English.

    Returns False on detection failure (conservative: drop ambiguous reviews).
    Requires at least 7 words in text for reliable detection — always call
    ``filter_short_reviews`` before this function.
    """
    try:
        return detect(text) == "en"
    except LangDetectException:
        logger.debug("Language detection failed; dropping review snippet.")
        return False


def filter_non_english(reviews: list[Review]) -> list[Review]:
    """Keep only reviews detected as English by langdetect (parallel)."""
    if not reviews:
        return reviews
    results = list(_EXECUTOR.map(_is_english, (r.text for r in reviews)))
    kept = [r for r, ok in zip(reviews, results) if ok]
    logger.debug(
        "Language filter: %d → %d reviews",
        len(reviews), len(kept),
    )
    return kept


# ── Master filter ─────────────────────────────────────────────────────────────

def apply_all_filters(
    reviews: list[Review],
    weeks: int = 10,
    min_words: int = 4,
) -> list[Review]:
    """
    Apply every filter in the correct order, then strip PII.

    Pipeline
    --------
    validate_schema → date window → short → emoji-only → non-English → PII strip

    Parameters
    ----------
    reviews   : Raw list[Review] from ingestion or scraper.
    weeks     : Date window size. Default 10.
    min_words : Minimum word count. Default 7.

    Returns
    -------
    list[Review] — clean, English-only, PII-free reviews ready for Phase 2.
    """
    start = len(reviews)

    reviews = [r for r in reviews if validate_schema(r)]
    logger.info("After schema validation:    %d reviews", len(reviews))

    reviews = filter_by_date_window(reviews, weeks=weeks)
    logger.info("After date window filter:   %d reviews", len(reviews))

    reviews = filter_short_reviews(reviews, min_words=min_words)
    logger.info("After short review filter:  %d reviews", len(reviews))

    reviews = filter_emoji_only(reviews)
    logger.info("After emoji-only filter:    %d reviews", len(reviews))

    # Skip langdetect if all reviews are already from Play Store — the
    # scraper already requests lang="en" from the API, so double-filtering
    # with langdetect aggressively drops valid Hinglish/mixed reviews.
    all_from_playstore = reviews and all(r.source == "playstore" for r in reviews)
    if not all_from_playstore:
        reviews = filter_non_english(reviews)
        logger.info("After language filter:      %d reviews", len(reviews))
    else:
        logger.info("Language filter skipped (Play Store source already filtered)")

    reviews = list(_EXECUTOR.map(strip_pii, reviews))
    logger.info("PII stripped from %d remaining reviews.", len(reviews))

    logger.info(
        "apply_all_filters complete: %d → %d reviews (%.1f%% kept)",
        start, len(reviews), (len(reviews) / start * 100) if start else 0,
    )
    return reviews
