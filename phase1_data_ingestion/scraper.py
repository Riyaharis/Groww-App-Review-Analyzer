"""
Fetches reviews from Google Play Store and Apple App Store.

Public APIs only — no authentication required.

Saves raw (unfiltered) results to data/raw/ before any filtering so the
source data is always preserved and auditable.

Usage
-----
    from phase1_data_ingestion.scraper import fetch_playstore_reviews, save_reviews

    reviews = fetch_playstore_reviews(count=5000)
    save_reviews(reviews)          # → data/raw/reviews_YYYY-MM-DD.json
"""

import json
import logging
import os
from datetime import date
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from .models import Review

load_dotenv()
logger = logging.getLogger(__name__)

# ── App identifiers (override via .env) ───────────────────────────────────────
PLAYSTORE_APP_ID: str = os.getenv("PLAYSTORE_APP_ID", "com.nextbillion.groww")
APPSTORE_APP_ID: str = os.getenv("APPSTORE_APP_ID", "1404540399")
APPSTORE_APP_NAME: str = os.getenv("APPSTORE_APP_NAME", "groww-stocks-mutual-funds")

# Resolved path: <project_root>/data/raw/
_RAW_DIR = Path(__file__).parent.parent / "data" / "raw"


# ── Play Store ────────────────────────────────────────────────────────────────

def fetch_playstore_reviews(
    app_id: str = PLAYSTORE_APP_ID,
    count: int = 5000,
    country: str = "in",
) -> list[Review]:
    """
    Fetch up to *count* reviews from Google Play Store (public endpoint).

    Parameters
    ----------
    app_id  : Play Store package name.
    count   : Maximum number of reviews to download (capped at 5000).
    country : Two-letter country code for the store locale.

    Returns
    -------
    list[Review] — unfiltered, may contain non-English / short reviews.
    """
    # Import here so tests can mock without installing the library
    from google_play_scraper import Sort, reviews as gp_reviews  # noqa: PLC0415

    count = min(count, 5000)
    logger.info("Fetching up to %d Play Store reviews for '%s' ...", count, app_id)

    result, _ = gp_reviews(
        app_id,
        lang="en",
        country=country,
        sort=Sort.NEWEST,
        count=count,
        filter_score_with=None,  # all star ratings
    )

    reviews_out: list[Review] = []
    for r in result:
        try:
            posted_date = r["at"].date() if hasattr(r["at"], "date") else r["at"]
            reviews_out.append(
                Review(
                    rating=int(r["score"]),
                    text=(r.get("content") or "").strip(),
                    date=posted_date,
                    source="playstore",
                )
            )
        except (KeyError, ValueError, TypeError) as exc:
            logger.warning("Skipping malformed Play Store entry: %s", exc)

    logger.info("Fetched %d raw Play Store reviews.", len(reviews_out))
    return reviews_out


# ── App Store ─────────────────────────────────────────────────────────────────

def fetch_appstore_reviews(
    app_id: str = APPSTORE_APP_ID,
    app_name: str = APPSTORE_APP_NAME,
    count: int = 5000,
    country: str = "in",
) -> list[Review]:
    """
    Fetch up to *count* reviews from Apple App Store (public RSS).

    Note: The App Store public RSS caps at ~500 reviews per page; the
    ``app-store-scraper`` library paginates automatically up to *count*.

    Parameters
    ----------
    app_id   : Numeric App Store ID (string).
    app_name : App name slug as it appears in the store URL.
    count    : Maximum number of reviews to download (capped at 5000).
    country  : Two-letter country code for the store locale.
    """
    from app_store_scraper import AppStore  # noqa: PLC0415

    count = min(count, 5000)
    logger.info(
        "Fetching up to %d App Store reviews for '%s' (id=%s) ...",
        count, app_name, app_id,
    )

    app = AppStore(country=country, app_name=app_name, app_id=app_id)
    app.review(how_many=count)

    reviews_out: list[Review] = []
    for r in app.reviews:
        try:
            posted = r["date"]
            if hasattr(posted, "date"):
                posted = posted.date()
            reviews_out.append(
                Review(
                    rating=int(r["rating"]),
                    text=(r.get("review") or "").strip(),
                    date=posted,
                    source="appstore",
                )
            )
        except (KeyError, ValueError, TypeError) as exc:
            logger.warning("Skipping malformed App Store entry: %s", exc)

    logger.info("Fetched %d raw App Store reviews.", len(reviews_out))
    return reviews_out


# ── Persistence ───────────────────────────────────────────────────────────────

def save_reviews(
    reviews_list: list[Review],
    path: Optional[Path | str] = None,
) -> Path:
    """
    Persist *reviews_list* as a JSON array to *path*.

    If *path* is omitted, defaults to ``data/raw/reviews_YYYY-MM-DD.json``
    using today's date.

    The JSON schema per item:
        { "rating": int, "text": str, "date": "YYYY-MM-DD", "source": str }

    Title is NOT included (by design).

    Returns
    -------
    Path — the file that was written.
    """
    if path is None:
        _RAW_DIR.mkdir(parents=True, exist_ok=True)
        path = _RAW_DIR / f"reviews_{date.today().isoformat()}.json"

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    payload = [
        {
            "rating": r.rating,
            "text": r.text,
            "date": r.date.isoformat(),
            "source": r.source,
        }
        for r in reviews_list
    ]

    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("Saved %d reviews → %s", len(reviews_list), path)
    return path
