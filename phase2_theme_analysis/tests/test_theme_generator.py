"""
Tests for phase2_theme_analysis.theme_generator

chat_complete is mocked throughout — no real Groq calls.
"""

import json
from datetime import date
from unittest.mock import patch

import pytest

from phase1_data_ingestion.models import Review
from phase2_theme_analysis.theme_generator import ThemeCountError, generate_themes


# ── Helpers ───────────────────────────────────────────────────────────────────


def make_review(
    text: str = "This is a valid review with enough words for the test",
    rating: int = 3,
) -> Review:
    return Review(rating=rating, text=text, date=date.today(), source="playstore")


def _themes_json(
    count: int,
    include_supporting: bool = True,
    label_override: str | None = None,
) -> str:
    """Build a well-formed themes JSON string with *count* themes."""
    themes = []
    for i in range(1, count + 1):
        label = label_override or f"Theme {i} Label"
        t: dict = {
            "id": f"T{i}",
            "label": label,
            "description": f"Description for theme number {i} in the review corpus.",
            "supporting_reviews": (
                [{"rating": 3, "text": f"Supporting review text for theme {i} here"}]
                if include_supporting
                else []
            ),
        }
        themes.append(t)
    return json.dumps({"themes": themes})


def _reviews(n: int = 10) -> list[Review]:
    return [
        make_review(f"Review number {i} with enough words to be processed here")
        for i in range(n)
    ]


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestGenerateThemes:
    def test_valid_4_themes_parsed_correctly(self):
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value=_themes_json(4),
        ):
            themes = generate_themes(_reviews())
        assert len(themes) == 4
        assert themes[0].id == "T1"
        assert themes[0].label == "Theme 1 Label"
        assert themes[0].supporting_reviews

    def test_valid_3_themes_passes(self):
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value=_themes_json(3),
        ):
            themes = generate_themes(_reviews())
        assert len(themes) == 3

    def test_valid_5_themes_passes(self):
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value=_themes_json(5),
        ):
            themes = generate_themes(_reviews())
        assert len(themes) == 5

    def test_6_themes_triggers_retry_then_raises(self):
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value=_themes_json(6),
        ):
            with pytest.raises(ThemeCountError):
                generate_themes(_reviews())

    def test_2_themes_triggers_retry_then_raises(self):
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value=_themes_json(2),
        ):
            with pytest.raises(ThemeCountError):
                generate_themes(_reviews())

    def test_two_consecutive_bad_responses_raise_theme_count_error(self):
        """First call: 2 themes (too few). Second call: still 2 themes."""
        bad = _themes_json(2)
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            side_effect=[bad, bad],
        ):
            with pytest.raises(ThemeCountError):
                generate_themes(_reviews())

    def test_retry_succeeds_on_second_attempt(self):
        """First call invalid (6 themes); second call valid (3 themes)."""
        bad = _themes_json(6)
        good = _themes_json(3)
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            side_effect=[bad, good],
        ):
            themes = generate_themes(_reviews())
        assert len(themes) == 3

    def test_theme_label_truncated_to_5_words(self):
        long_label = "This Label Has Seven Words Total Here"  # 7 words
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value=_themes_json(3, label_override=long_label),
        ):
            themes = generate_themes(_reviews())
        for t in themes:
            assert len(t.label.split()) <= 5

    def test_theme_missing_supporting_reviews_triggers_retry(self):
        """First call: empty supporting_reviews on all themes → invalid.
        Second call: valid supporting_reviews."""
        no_support = _themes_json(3, include_supporting=False)
        valid = _themes_json(3, include_supporting=True)
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            side_effect=[no_support, valid],
        ):
            themes = generate_themes(_reviews())
        assert len(themes) == 3
        assert all(t.supporting_reviews for t in themes)

    def test_pii_stripped_from_supporting_review_text(self):
        data = {
            "themes": [
                {
                    "id": "T1",
                    "label": "Login Issue",
                    "description": "Users cannot authenticate.",
                    "supporting_reviews": [
                        {"rating": 1, "text": "Contact me at user@example.com for help"},
                    ],
                },
                {
                    "id": "T2",
                    "label": "App Performance",
                    "description": "App is slow.",
                    "supporting_reviews": [
                        {"rating": 2, "text": "App loads slowly on my phone every time"},
                    ],
                },
                {
                    "id": "T3",
                    "label": "Positive Experience",
                    "description": "Users love the app.",
                    "supporting_reviews": [
                        {"rating": 5, "text": "Great investment app love using it daily"},
                    ],
                },
            ]
        }
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value=json.dumps(data),
        ):
            themes = generate_themes(_reviews())

        t1 = next(t for t in themes if t.id == "T1")
        assert "user@example.com" not in t1.supporting_reviews[0].text
        assert "[REDACTED]" in t1.supporting_reviews[0].text

    def test_supporting_reviews_capped_at_3(self):
        """LLM returns 5 supporting_reviews per theme; only 3 should be kept."""
        data = {
            "themes": [
                {
                    "id": f"T{i}",
                    "label": f"Theme {i}",
                    "description": "A theme description here.",
                    "supporting_reviews": [
                        {"rating": 3, "text": f"Review {j} for theme {i} has text"}
                        for j in range(5)
                    ],
                }
                for i in range(1, 4)
            ]
        }
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value=json.dumps(data),
        ):
            themes = generate_themes(_reviews())

        for t in themes:
            assert len(t.supporting_reviews) <= 3

    def test_unparseable_json_on_both_attempts_raises(self):
        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value="not valid json at all >>>",
        ):
            with pytest.raises(ThemeCountError):
                generate_themes(_reviews())

    def test_returns_theme_objects_with_supporting_review_type(self):
        from phase2_theme_analysis.models import SupportingReview, Theme

        with patch(
            "phase2_theme_analysis.theme_generator.chat_complete",
            return_value=_themes_json(3),
        ):
            themes = generate_themes(_reviews())

        assert all(isinstance(t, Theme) for t in themes)
        assert all(
            isinstance(sr, SupportingReview)
            for t in themes
            for sr in t.supporting_reviews
        )
