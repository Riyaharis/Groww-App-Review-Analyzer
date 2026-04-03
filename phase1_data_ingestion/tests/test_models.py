"""
Tests for phase1_data_ingestion.models.Review
"""

import pytest
from datetime import date

from phase1_data_ingestion.models import Review


# ── Happy-path creation ───────────────────────────────────────────────────────

def test_valid_playstore_review():
    r = Review(rating=4, text="Great investment app", date=date(2025, 1, 15), source="playstore")
    assert r.rating == 4
    assert r.text == "Great investment app"
    assert r.date == date(2025, 1, 15)
    assert r.source == "playstore"


def test_valid_appstore_review():
    r = Review(rating=5, text="Love this app!", date=date(2025, 2, 1), source="appstore")
    assert r.source == "appstore"


def test_all_valid_ratings():
    for star in range(1, 6):
        r = Review(rating=star, text="some text", date=date(2025, 1, 1), source="playstore")
        assert r.rating == star


def test_dataclass_equality():
    r1 = Review(rating=3, text="ok", date=date(2025, 1, 1), source="playstore")
    r2 = Review(rating=3, text="ok", date=date(2025, 1, 1), source="playstore")
    assert r1 == r2


# ── Rating validation ─────────────────────────────────────────────────────────

def test_rating_zero_raises():
    with pytest.raises(ValueError, match="rating"):
        Review(rating=0, text="text", date=date(2025, 1, 1), source="playstore")


def test_rating_six_raises():
    with pytest.raises(ValueError, match="rating"):
        Review(rating=6, text="text", date=date(2025, 1, 1), source="playstore")


def test_rating_negative_raises():
    with pytest.raises(ValueError, match="rating"):
        Review(rating=-1, text="text", date=date(2025, 1, 1), source="playstore")


# ── Source validation ─────────────────────────────────────────────────────────

def test_invalid_source_raises():
    with pytest.raises(ValueError, match="source"):
        Review(rating=3, text="text", date=date(2025, 1, 1), source="twitter")


def test_empty_source_raises():
    with pytest.raises(ValueError, match="source"):
        Review(rating=3, text="text", date=date(2025, 1, 1), source="")


def test_source_case_sensitive():
    # "PlayStore" is not a valid source; must be lowercase
    with pytest.raises(ValueError, match="source"):
        Review(rating=3, text="text", date=date(2025, 1, 1), source="PlayStore")


# ── No title field ────────────────────────────────────────────────────────────

def test_review_has_no_title_field():
    r = Review(rating=4, text="Nice", date=date(2025, 1, 1), source="playstore")
    assert not hasattr(r, "title"), "Review must not have a title field"
