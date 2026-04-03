"""
Load reviews from a local CSV or JSON file.

Accepts both our own saved format (from scraper.save_reviews) and the
common column-name variants found in Play Store / App Store exports:

    text columns  → "text" | "content" | "review"
    rating column → "rating" | "score"
    date column   → "date" | "at" | "dateTime"
    source column → "source"  (optional, defaults to "playstore")

Usage
-----
    from phase1_data_ingestion.ingestion import load_reviews

    reviews = load_reviews("data/raw/groww_reviews.csv")
    reviews = load_reviews("data/raw/groww_reviews.json")
"""

import csv
import json
import logging
from pathlib import Path

from dateutil import parser as dateutil_parser

from .models import Review

logger = logging.getLogger(__name__)

# Column-name aliases accepted in CSV / JSON exports
_TEXT_COLS = ("text", "content", "review")
_RATING_COLS = ("rating", "score")
_DATE_COLS = ("date", "at", "dateTime", "datetime")


def _parse_date(value: str):
    """Parse any common date string into a ``datetime.date``."""
    return dateutil_parser.parse(str(value)).date()


def _pick(row: dict, candidates: tuple[str, ...], default: str = "") -> str:
    """Return the value of the first matching key found in *row*."""
    for key in candidates:
        if key in row and row[key] is not None:
            return str(row[key]).strip()
    return default


# ── CSV loader ────────────────────────────────────────────────────────────────

def _load_csv(path: Path) -> list[Review]:
    reviews: list[Review] = []

    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        fieldnames = set(reader.fieldnames or [])

        # Validate required columns are present in the header
        rating_col = next((c for c in _RATING_COLS if c in fieldnames), None)
        date_col = next((c for c in _DATE_COLS if c in fieldnames), None)
        text_col = next((c for c in _TEXT_COLS if c in fieldnames), None)

        if rating_col is None:
            raise ValueError(
                f"CSV '{path.name}' has no rating column. "
                f"Expected one of: {_RATING_COLS}"
            )
        if date_col is None:
            raise ValueError(
                f"CSV '{path.name}' has no date column. "
                f"Expected one of: {_DATE_COLS}"
            )
        if text_col is None:
            raise ValueError(
                f"CSV '{path.name}' has no text column. "
                f"Expected one of: {_TEXT_COLS}"
            )

        for i, row in enumerate(reader, start=2):  # row 1 is header
            try:
                reviews.append(
                    Review(
                        rating=int(float(row[rating_col])),
                        text=row[text_col].strip(),
                        date=_parse_date(row[date_col]),
                        source=row.get("source", "playstore").strip().lower() or "playstore",
                    )
                )
            except (ValueError, KeyError) as exc:
                logger.warning("Row %d in '%s' skipped: %s", i, path.name, exc)

    return reviews


# ── JSON loader ───────────────────────────────────────────────────────────────

def _load_json(path: Path) -> list[Review]:
    raw = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(raw, list):
        raise ValueError(
            f"'{path.name}' must contain a JSON array at the top level, "
            f"got {type(raw).__name__}."
        )

    reviews: list[Review] = []
    for i, item in enumerate(raw):
        try:
            rating_val = next(
                (item[k] for k in _RATING_COLS if k in item), None
            )
            if rating_val is None:
                raise KeyError(f"no rating key ({_RATING_COLS}) in item {i}")

            date_val = next(
                (item[k] for k in _DATE_COLS if k in item), None
            )
            if date_val is None:
                raise KeyError(f"no date key ({_DATE_COLS}) in item {i}")

            text_val = next(
                (item[k] for k in _TEXT_COLS if k in item and item[k]), ""
            )

            reviews.append(
                Review(
                    rating=int(rating_val),
                    text=str(text_val).strip(),
                    date=_parse_date(date_val),
                    source=str(item.get("source", "playstore")).lower() or "playstore",
                )
            )
        except (KeyError, ValueError, TypeError) as exc:
            logger.warning("Item %d in '%s' skipped: %s", i, path.name, exc)

    return reviews


# ── Public API ────────────────────────────────────────────────────────────────

def load_reviews(path: str | Path) -> list[Review]:
    """
    Load reviews from *path* (a ``.csv`` or ``.json`` file).

    Parameters
    ----------
    path : str | Path
        Absolute or relative path to the review file.

    Returns
    -------
    list[Review]
        Raw, unfiltered Review objects. Empty list if the file has no
        parseable rows.

    Raises
    ------
    FileNotFoundError
        If *path* does not exist.
    ValueError
        If the extension is not ``.csv`` / ``.json``, if a required column
        is absent from a CSV header, or if a JSON file is not a top-level
        array.
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Reviews file not found: {path}")

    ext = path.suffix.lower()
    if ext == ".csv":
        result = _load_csv(path)
    elif ext == ".json":
        result = _load_json(path)
    else:
        raise ValueError(
            f"Unsupported file format '{ext}'. Only .csv and .json are accepted."
        )

    logger.info("Loaded %d reviews from '%s'.", len(result), path.name)
    return result
