"""
Tests for phase3_note_generation.quote_selector

No real API calls — all inputs are constructed in-process.
"""

import pytest

from phase2_theme_analysis.models import SupportingReview, Theme
from phase3_note_generation.quote_selector import _MAX_QUOTE_WORDS, select_quotes


# ── Helpers ───────────────────────────────────────────────────────────────────


def make_sr(text: str, rating: int = 3) -> SupportingReview:
    return SupportingReview(rating=rating, text=text)


def make_theme(
    tid: str,
    review_count: int,
    texts: list[str],
) -> Theme:
    return Theme(
        id=tid,
        label=f"Label {tid}",
        description=f"Description for {tid}.",
        supporting_reviews=[make_sr(t) for t in texts],
        review_count=review_count,
    )


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestSelectQuotes:
    def test_returns_exactly_3_quotes_for_3_or_more_themes(self):
        themes = [
            make_theme("T1", 50, ["Great app works well on my phone every day"]),
            make_theme("T2", 30, ["Login is broken cannot access my account at all"]),
            make_theme("T3", 20, ["Customer support is very slow to respond to issues"]),
            make_theme("T4", 10, ["SIP feature works but needs improvement in design"]),
        ]
        quotes = select_quotes(themes, n=3)
        assert len(quotes) == 3

    def test_top_themes_selected_by_review_count_descending(self):
        """The theme with the highest review_count must be quoted first."""
        themes = [
            make_theme("T1", 5,  ["Low volume theme text here today"]),
            make_theme("T2", 80, ["High volume theme text here today"]),
            make_theme("T3", 40, ["Mid volume theme text here today"]),
        ]
        quotes = select_quotes(themes, n=3)
        # T2 (80) > T3 (40) > T1 (5)
        assert "High volume" in quotes[0]
        assert "Mid volume" in quotes[1]
        assert "Low volume" in quotes[2]

    def test_pii_stripped_from_quote_before_return(self):
        """Email address in supporting_review.text must be redacted."""
        themes = [
            make_theme("T1", 50, ["Contact me at user@example.com for login help here"]),
            make_theme("T2", 30, ["App crashes on portfolio screen every single time"]),
            make_theme("T3", 20, ["Withdrawal is stuck for days with no update from support"]),
        ]
        quotes = select_quotes(themes, n=3)
        assert "user@example.com" not in quotes[0]
        assert "[REDACTED]" in quotes[0]

    def test_quote_longer_than_40_words_is_truncated(self):
        """A supporting_review with > 40 words must be trimmed to ≤ 40 words."""
        long_text = " ".join([f"word{i}" for i in range(60)])  # 60 words
        themes = [
            make_theme("T1", 50, [long_text]),
            make_theme("T2", 30, ["Short text here for second theme"]),
            make_theme("T3", 20, ["Short text here for third theme"]),
        ]
        quotes = select_quotes(themes, n=3)
        # After truncation: 40 "wordN" tokens (the "..." is attached to the last)
        assert len(quotes[0].split()) <= _MAX_QUOTE_WORDS
        assert quotes[0].endswith("...")

    def test_returns_fewer_quotes_if_fewer_themes_available(self):
        """With only 1 theme, only 1 quote should be returned."""
        themes = [make_theme("T1", 50, ["Only theme text here for this test today"])]
        quotes = select_quotes(themes, n=3)
        assert len(quotes) == 1

    def test_returns_empty_list_when_no_themes(self):
        assert select_quotes([], n=3) == []

    def test_theme_with_multiple_supporting_picks_longest(self):
        """select_quotes must pick the most word-rich supporting_review."""
        short_sr = "Short review text."
        long_sr = "This is a much longer supporting review with many more descriptive words in it here"
        themes = [
            make_theme("T1", 50, [short_sr, long_sr]),
            make_theme("T2", 30, ["Second theme review text here"]),
            make_theme("T3", 20, ["Third theme review text here"]),
        ]
        quotes = select_quotes(themes, n=3)
        # The longer text (or its truncated form) must be chosen for T1
        assert "much longer" in quotes[0]

    def test_theme_with_no_supporting_reviews_is_skipped(self):
        """A theme without supporting_reviews must not produce a quote."""
        themes = [
            Theme(
                id="T1", label="Empty", description="No reviews.",
                supporting_reviews=[], review_count=100,
            ),
            make_theme("T2", 50, ["Good app works well on my device today"]),
        ]
        quotes = select_quotes(themes, n=3)
        assert len(quotes) == 1
        assert "Good app" in quotes[0]

    def test_quotes_are_strings(self):
        themes = [
            make_theme("T1", 30, ["Review text for theme one here today"]),
            make_theme("T2", 20, ["Review text for theme two here today"]),
            make_theme("T3", 10, ["Review text for theme three here today"]),
        ]
        quotes = select_quotes(themes, n=3)
        assert all(isinstance(q, str) for q in quotes)
