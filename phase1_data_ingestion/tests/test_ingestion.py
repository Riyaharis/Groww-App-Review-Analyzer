"""
Tests for phase1_data_ingestion.ingestion.load_reviews
"""

import json
import pytest
from datetime import date
from pathlib import Path

from phase1_data_ingestion.ingestion import load_reviews
from phase1_data_ingestion.models import Review


# ── Helpers ───────────────────────────────────────────────────────────────────

def write_csv(tmp_path: Path, content: str, filename: str = "reviews.csv") -> Path:
    p = tmp_path / filename
    p.write_text(content, encoding="utf-8")
    return p


def write_json(tmp_path: Path, data: list, filename: str = "reviews.json") -> Path:
    p = tmp_path / filename
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


# ── CSV — happy path ──────────────────────────────────────────────────────────

def test_load_valid_csv(tmp_path):
    csv_content = (
        "rating,text,date,source\n"
        "5,Excellent app for tracking investments,2025-01-15,playstore\n"
        "3,Decent but crashes sometimes on my phone,2025-02-01,playstore\n"
    )
    reviews = load_reviews(write_csv(tmp_path, csv_content))
    assert len(reviews) == 2
    assert reviews[0].rating == 5
    assert reviews[0].source == "playstore"
    assert reviews[1].rating == 3


def test_load_csv_maps_content_column(tmp_path):
    csv_content = (
        "rating,content,date,source\n"
        "4,Good app overall but some features missing,2025-01-10,playstore\n"
    )
    reviews = load_reviews(write_csv(tmp_path, csv_content))
    assert len(reviews) == 1
    assert reviews[0].text == "Good app overall but some features missing"


def test_load_csv_maps_review_column(tmp_path):
    csv_content = (
        "score,review,at,source\n"
        "2,App is slow and lags quite a lot,2025-01-20,playstore\n"
    )
    reviews = load_reviews(write_csv(tmp_path, csv_content))
    assert len(reviews) == 1
    assert reviews[0].rating == 2


def test_load_csv_defaults_source_to_playstore(tmp_path):
    csv_content = (
        "rating,text,date\n"
        "4,App works fine for basic needs really,2025-01-10\n"
    )
    reviews = load_reviews(write_csv(tmp_path, csv_content))
    assert reviews[0].source == "playstore"


def test_load_csv_mixed_date_formats(tmp_path):
    csv_content = (
        "rating,text,date,source\n"
        "5,Good app I use it every single day,2025-01-15,playstore\n"
        "4,Nice interface and smooth transitions always,January 20 2025,appstore\n"
        "3,Average performance but acceptable for daily use,2025/02/01,playstore\n"
    )
    reviews = load_reviews(write_csv(tmp_path, csv_content))
    assert len(reviews) == 3
    assert reviews[0].date == date(2025, 1, 15)
    assert reviews[1].date == date(2025, 1, 20)
    assert reviews[2].date == date(2025, 2, 1)


def test_load_csv_skips_malformed_rows(tmp_path):
    csv_content = (
        "rating,text,date,source\n"
        "5,Good app for investing money daily,2025-01-15,playstore\n"
        "bad,This rating is not a number at all,2025-01-16,playstore\n"  # bad rating
        "4,Another valid review here for testing,2025-01-17,playstore\n"
    )
    reviews = load_reviews(write_csv(tmp_path, csv_content))
    assert len(reviews) == 2  # malformed row silently skipped


def test_load_empty_csv_returns_empty_list(tmp_path):
    csv_content = "rating,text,date,source\n"
    reviews = load_reviews(write_csv(tmp_path, csv_content))
    assert reviews == []


def test_load_csv_missing_rating_column_raises(tmp_path):
    csv_content = "text,date,source\nsome text,2025-01-01,playstore\n"
    with pytest.raises(ValueError, match="rating"):
        load_reviews(write_csv(tmp_path, csv_content))


def test_load_csv_missing_date_column_raises(tmp_path):
    csv_content = "rating,text,source\n4,some text,playstore\n"
    with pytest.raises(ValueError, match="date"):
        load_reviews(write_csv(tmp_path, csv_content))


def test_load_csv_missing_text_column_raises(tmp_path):
    csv_content = "rating,date,source\n4,2025-01-01,playstore\n"
    with pytest.raises(ValueError, match="text"):
        load_reviews(write_csv(tmp_path, csv_content))


# ── JSON — happy path ─────────────────────────────────────────────────────────

def test_load_valid_json(tmp_path):
    data = [
        {"rating": 5, "text": "Best mutual fund app available in India", "date": "2025-01-15", "source": "playstore"},
        {"rating": 2, "text": "Too many bugs in the latest version update", "date": "2025-02-01", "source": "appstore"},
    ]
    reviews = load_reviews(write_json(tmp_path, data))
    assert len(reviews) == 2
    assert reviews[0].rating == 5
    assert reviews[1].source == "appstore"


def test_load_json_maps_content_field(tmp_path):
    data = [{"rating": 4, "content": "Really smooth and fast trading experience", "date": "2025-01-10", "source": "playstore"}]
    reviews = load_reviews(write_json(tmp_path, data))
    assert reviews[0].text == "Really smooth and fast trading experience"


def test_load_json_maps_score_field(tmp_path):
    data = [{"score": 3, "text": "OK app but needs better customer support", "date": "2025-01-10", "source": "playstore"}]
    reviews = load_reviews(write_json(tmp_path, data))
    assert reviews[0].rating == 3


def test_load_empty_json_returns_empty_list(tmp_path):
    reviews = load_reviews(write_json(tmp_path, []))
    assert reviews == []


def test_load_json_not_array_raises(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text('{"key": "value"}', encoding="utf-8")
    with pytest.raises(ValueError, match="array"):
        load_reviews(p)


def test_load_json_skips_malformed_items(tmp_path):
    data = [
        {"rating": 5, "text": "Awesome app for all my investments always", "date": "2025-01-15", "source": "playstore"},
        {"text": "Missing rating field in this entry here", "date": "2025-01-16", "source": "playstore"},  # no rating
        {"rating": 4, "text": "Another good review for the application", "date": "2025-01-17", "source": "playstore"},
    ]
    reviews = load_reviews(write_json(tmp_path, data))
    assert len(reviews) == 2


def test_load_json_defaults_source_to_playstore(tmp_path):
    data = [{"rating": 4, "text": "Works well for portfolio tracking daily", "date": "2025-01-10"}]
    reviews = load_reviews(write_json(tmp_path, data))
    assert reviews[0].source == "playstore"


# ── Error handling ────────────────────────────────────────────────────────────

def test_load_file_not_found_raises():
    with pytest.raises(FileNotFoundError):
        load_reviews("/nonexistent/path/reviews.csv")


def test_load_unsupported_format_raises(tmp_path):
    p = tmp_path / "reviews.txt"
    p.write_text("some content")
    with pytest.raises(ValueError, match="Unsupported"):
        load_reviews(p)


def test_load_accepts_string_path(tmp_path):
    csv_content = (
        "rating,text,date,source\n"
        "5,Great app for all kinds of investments,2025-01-15,playstore\n"
    )
    p = write_csv(tmp_path, csv_content)
    # Pass as str, not Path
    reviews = load_reviews(str(p))
    assert len(reviews) == 1


# ── Return type ───────────────────────────────────────────────────────────────

def test_load_returns_review_objects(tmp_path):
    data = [{"rating": 4, "text": "Good app overall but crashes sometimes", "date": "2025-01-10", "source": "playstore"}]
    reviews = load_reviews(write_json(tmp_path, data))
    assert all(isinstance(r, Review) for r in reviews)
