"""
Tests for phase2_theme_analysis.theme_grouper

chat_complete is mocked throughout — no real Groq calls.
"""

import json
from datetime import date
from unittest.mock import patch

import pytest

from phase1_data_ingestion.models import Review
from phase2_theme_analysis.models import ReviewWithTheme, SupportingReview, Theme
from phase2_theme_analysis.theme_grouper import assign_themes


# ── Helpers ───────────────────────────────────────────────────────────────────


def make_review(
    text: str = "Some review text here for testing purposes today",
    rating: int = 3,
) -> Review:
    return Review(rating=rating, text=text, date=date.today(), source="playstore")


def make_themes() -> list[Theme]:
    return [
        Theme(
            id="T1",
            label="Login Issues",
            description="Authentication problems.",
            supporting_reviews=[SupportingReview(rating=1, text="Cannot login at all")],
        ),
        Theme(
            id="T2",
            label="Positive Experience",
            description="Happy users.",
            supporting_reviews=[SupportingReview(rating=5, text="Great app overall")],
        ),
        Theme(
            id="T3",
            label="Performance Problems",
            description="Slowness and crashes.",
            supporting_reviews=[SupportingReview(rating=2, text="App is very slow")],
        ),
    ]


def _assignments_json(pairs: list[tuple[int, str]]) -> str:
    """Build an LLM-style assignments JSON string."""
    return json.dumps(
        {
            "assignments": [
                {"review_index": idx, "theme_id": tid} for idx, tid in pairs
            ]
        }
    )


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestAssignThemes:
    def test_empty_review_list_returns_empty(self):
        result = assign_themes([], make_themes())
        assert result == []

    def test_every_review_has_a_theme_id(self):
        reviews = [make_review() for _ in range(5)]
        resp = _assignments_json([(i, "T1") for i in range(5)])
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete", return_value=resp
        ):
            result = assign_themes(reviews, make_themes())
        assert all(r.theme_id for r in result)

    def test_theme_id_matches_one_of_generated_themes(self):
        reviews = [make_review() for _ in range(3)]
        valid_ids = {"T1", "T2", "T3"}
        resp = _assignments_json([(0, "T1"), (1, "T2"), (2, "T3")])
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete", return_value=resp
        ):
            result = assign_themes(reviews, make_themes())
        assert all(r.theme_id in valid_ids for r in result)

    def test_review_with_ambiguous_text_is_not_dropped(self):
        """Even a very short or ambiguous text must appear in the output."""
        reviews = [make_review(text="ok")]
        resp = _assignments_json([(0, "T2")])
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete", return_value=resp
        ):
            result = assign_themes(reviews, make_themes())
        assert len(result) == 1
        assert result[0].theme_id == "T2"

    def test_unassigned_review_gets_fallback_theme(self):
        """LLM only returns assignment for index 0; index 1 and 2 get fallback."""
        reviews = [make_review() for _ in range(3)]
        resp = _assignments_json([(0, "T1")])
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete", return_value=resp
        ):
            result = assign_themes(reviews, make_themes())
        assert len(result) == 3
        assert all(r.theme_id for r in result)  # no empty / None theme IDs

    def test_invalid_theme_id_from_llm_uses_fallback(self):
        """LLM returns an ID not in the theme list; fallback must be applied."""
        reviews = [make_review()]
        resp = _assignments_json([(0, "T99")])
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete", return_value=resp
        ):
            result = assign_themes(reviews, make_themes())
        assert len(result) == 1
        assert result[0].theme_id in {"T1", "T2", "T3"}

    def test_result_length_matches_input_length(self):
        reviews = [make_review() for _ in range(7)]
        resp = _assignments_json([(i, "T1") for i in range(7)])
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete", return_value=resp
        ):
            result = assign_themes(reviews, make_themes())
        assert len(result) == 7

    def test_output_preserves_original_review_objects(self):
        reviews = [make_review(text="Preserved review object text here today")]
        resp = _assignments_json([(0, "T1")])
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete", return_value=resp
        ):
            result = assign_themes(reviews, make_themes())
        assert result[0].review is reviews[0]

    def test_output_contains_review_with_theme_instances(self):
        reviews = [make_review() for _ in range(3)]
        resp = _assignments_json([(i, "T1") for i in range(3)])
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete", return_value=resp
        ):
            result = assign_themes(reviews, make_themes())
        assert all(isinstance(r, ReviewWithTheme) for r in result)

    def test_review_count_updated_on_themes(self):
        """assign_themes must update Theme.review_count as a side-effect."""
        reviews = [make_review() for _ in range(4)]
        resp = _assignments_json(
            [(0, "T1"), (1, "T1"), (2, "T2"), (3, "T3")]
        )
        themes = make_themes()
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete", return_value=resp
        ):
            assign_themes(reviews, themes)

        id_to_count = {t.id: t.review_count for t in themes}
        assert id_to_count["T1"] == 2
        assert id_to_count["T2"] == 1
        assert id_to_count["T3"] == 1

    def test_malformed_llm_json_falls_back_for_all_reviews(self):
        """If the LLM returns garbage JSON, all reviews get the fallback theme."""
        reviews = [make_review() for _ in range(3)]
        with patch(
            "phase2_theme_analysis.theme_grouper.chat_complete",
            return_value="not json >>>",
        ):
            result = assign_themes(reviews, make_themes())
        assert len(result) == 3
        # All should receive the fallback (first theme = T1)
        assert all(r.theme_id == "T1" for r in result)
