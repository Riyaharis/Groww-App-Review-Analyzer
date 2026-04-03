"""
Tests for phase3_note_generation.note_builder

All file I/O uses pytest's tmp_path fixture — nothing written to the real
output/ directory.
"""

from datetime import date
from pathlib import Path

import pytest

from phase2_theme_analysis.models import SupportingReview, Theme
from phase3_note_generation.note_builder import _NOTE_MAX_WORDS, build_note, word_count


# ── Helpers ───────────────────────────────────────────────────────────────────


def make_theme(tid: str, label: str, review_count: int, description: str = "A theme.") -> Theme:
    return Theme(
        id=tid,
        label=label,
        description=description,
        supporting_reviews=[SupportingReview(rating=3, text="Sample supporting review text here")],
        review_count=review_count,
    )


def sample_themes() -> list[Theme]:
    return [
        make_theme("T1", "Login Issues", 40),
        make_theme("T2", "App Performance", 30),
        make_theme("T3", "Positive Experience", 20),
    ]


def sample_quotes() -> list[str]:
    return [
        "Cannot log in with OTP not arriving on my phone",
        "App freezes on the mutual fund page every single time",
        "Great investment app with accurate portfolio tracking always",
    ]


def sample_actions() -> list[str]:
    return [
        "Fix OTP delivery to reduce login drop-off",
        "Optimise mutual fund page rendering speed",
        "Highlight positive features in onboarding flow",
    ]


FIXED_DATE = date(2026, 3, 22)


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestBuildNote:
    def test_assembled_note_contains_markdown_headers(self, tmp_path):
        note = build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        assert note.startswith("## Weekly App Pulse")
        assert "###" in note

    def test_note_contains_all_3_sections(self, tmp_path):
        note = build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        assert "### Top Themes" in note
        assert "### What Users Are Saying" in note
        assert "### 3 Things to Consider" in note

    def test_word_count_lte_250(self, tmp_path):
        note = build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        assert word_count(note) <= _NOTE_MAX_WORDS

    def test_week_ending_appears_in_header(self, tmp_path):
        note = build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        assert "2026-03-22" in note

    def test_theme_labels_appear_in_note(self, tmp_path):
        note = build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        assert "Login Issues" in note
        assert "App Performance" in note

    def test_quotes_appear_in_note(self, tmp_path):
        note = build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        # Quotes are wrapped as blockquotes: > "..."
        assert '> "' in note

    def test_actions_appear_in_note(self, tmp_path):
        note = build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        assert "Fix OTP delivery" in note

    def test_output_file_written_to_correct_path(self, tmp_path):
        build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        expected = tmp_path / "pulse_2026-03-22.md"
        assert expected.exists()
        assert expected.stat().st_size > 0

    def test_output_file_content_matches_return_value(self, tmp_path):
        note = build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        saved = (tmp_path / "pulse_2026-03-22.md").read_text(encoding="utf-8")
        assert note == saved

    def test_truncation_triggers_when_actions_are_very_long(self, tmp_path):
        """Actions with 30+ words each push the note over 250; must be truncated."""
        long_actions = [
            " ".join([f"word{j}" for j in range(30)]),  # 30 words each
            " ".join([f"item{j}" for j in range(30)]),
            " ".join([f"step{j}" for j in range(30)]),
        ]
        note = build_note(
            sample_themes(), sample_quotes(), long_actions,
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        assert word_count(note) <= _NOTE_MAX_WORDS

    def test_truncation_preserves_all_3_sections(self, tmp_path):
        """Even after truncation all three section headers must remain."""
        long_actions = [" ".join([f"word{j}" for j in range(30)])] * 3
        note = build_note(
            sample_themes(), sample_quotes(), long_actions,
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        assert "### Top Themes" in note
        assert "### What Users Are Saying" in note
        assert "### 3 Things to Consider" in note

    def test_output_dir_created_if_missing(self, tmp_path):
        nested = tmp_path / "deep" / "nested" / "dir"
        assert not nested.exists()
        build_note(
            sample_themes(), sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=nested,
        )
        assert nested.exists()

    def test_themes_sorted_by_review_count_in_output(self, tmp_path):
        """Top Themes section must list the highest-volume theme first."""
        themes = [
            make_theme("T1", "Low Volume Theme", 5),
            make_theme("T2", "High Volume Theme", 80),
            make_theme("T3", "Mid Volume Theme", 40),
        ]
        note = build_note(
            themes, sample_quotes(), sample_actions(),
            week_ending=FIXED_DATE, output_dir=tmp_path,
        )
        high_pos = note.index("High Volume")
        mid_pos = note.index("Mid Volume")
        low_pos = note.index("Low Volume")
        assert high_pos < mid_pos < low_pos

    def test_word_count_helper_counts_correctly(self):
        assert word_count("hello world") == 2
        assert word_count("one") == 1
        assert word_count("  spaced   out  ") == 2
        assert word_count("") == 0
