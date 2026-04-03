"""
Tests for phase5_integration.pipeline

All Groq and SMTP calls are mocked — no real external calls made.
Phase 1 (file I/O + filtering) runs against small in-memory CSV fixtures
built with today's date so they always pass the date-window filter.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

from phase2_theme_analysis.models import SupportingReview, Theme
from phase2_theme_analysis.theme_generator import ThemeCountError
from phase5_integration.config import PipelineConfig
from phase5_integration.pipeline import PipelineResult, main, run_pipeline

# ── Helpers ───────────────────────────────────────────────────────────────────

FIXED_DATE = date(2026, 3, 22)

_SAMPLE_ACTIONS = ["Fix login flow", "Improve load times", "Add dark mode"]


def make_themes() -> list[Theme]:
    """Return 3 pre-built Theme objects with review_count already populated."""
    return [
        Theme(
            id="T1", label="Login Issues",
            description="Users cannot authenticate.",
            supporting_reviews=[SupportingReview(rating=2, text="Cannot log in with OTP at all")],
            review_count=40,
        ),
        Theme(
            id="T2", label="App Performance",
            description="App is slow and crashes.",
            supporting_reviews=[SupportingReview(rating=2, text="App freezes on portfolio page every time")],
            review_count=30,
        ),
        Theme(
            id="T3", label="Positive Experience",
            description="Happy and satisfied users.",
            supporting_reviews=[SupportingReview(rating=5, text="Great investment app works perfectly")],
            review_count=20,
        ),
    ]


def make_reviews_csv(tmp_path: Path) -> Path:
    """
    Write a minimal CSV with 3 English reviews dated 1 week ago so they
    always pass Phase 1's date-window and language filters.
    """
    recent = (date.today() - timedelta(days=7)).isoformat()
    content = (
        "rating,text,date,source\n"
        f"4,Great app very easy to use for investing money here,{recent},playstore\n"
        f"2,App crashes on the mutual fund page every single time,{recent},playstore\n"
        f"1,Cannot log in OTP not arriving on my phone at all today,{recent},playstore\n"
    )
    path = tmp_path / "reviews.csv"
    path.write_text(content, encoding="utf-8")
    return path


def make_config(tmp_path: Path) -> PipelineConfig:
    """Return a PipelineConfig that writes output to tmp_path."""
    return PipelineConfig(
        notes_dir=tmp_path / "notes",
        emails_dir=tmp_path / "emails",
    )


def _pipeline_mocks(actions=None):
    """
    Context manager that mocks all Groq-facing functions in pipeline.py.
    Returns a mapping of mock names for assertions.
    """
    if actions is None:
        actions = _SAMPLE_ACTIONS
    return (
        patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
        patch("phase5_integration.pipeline.assign_themes", return_value=[]),
        patch("phase5_integration.pipeline.generate_actions", return_value=actions),
    )


# ── PipelineConfig tests ──────────────────────────────────────────────────────


class TestPipelineConfig:
    def test_default_review_weeks(self):
        assert PipelineConfig().review_weeks == 10

    def test_default_max_themes(self):
        assert PipelineConfig().max_themes == 5

    def test_default_note_max_words(self):
        assert PipelineConfig().note_max_words == 250

    def test_from_env_reads_review_weeks(self, monkeypatch):
        monkeypatch.setenv("REVIEW_WEEKS", "8")
        cfg = PipelineConfig.from_env()
        assert cfg.review_weeks == 8

    def test_from_env_reads_groq_model(self, monkeypatch):
        monkeypatch.setenv("GROQ_MODEL", "mixtral-8x7b-32768")
        cfg = PipelineConfig.from_env()
        assert cfg.groq_model == "mixtral-8x7b-32768"


# ── run_pipeline tests ────────────────────────────────────────────────────────


class TestRunPipeline:
    def test_returns_pipeline_result(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with _pipeline_mocks()[0], _pipeline_mocks()[1], _pipeline_mocks()[2]:
            with (
                patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
                patch("phase5_integration.pipeline.assign_themes", return_value=[]),
                patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
            ):
                result = run_pipeline(cfg, csv, week_ending=FIXED_DATE)
        assert isinstance(result, PipelineResult)

    def test_review_count_matches_filtered_input(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
        ):
            result = run_pipeline(cfg, csv, week_ending=FIXED_DATE)
        assert result.review_count == 3

    def test_note_word_count_matches_file(self, tmp_path):
        from phase3_note_generation.note_builder import word_count as wc

        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
        ):
            result = run_pipeline(cfg, csv, week_ending=FIXED_DATE)
        file_words = wc(result.note_path.read_text(encoding="utf-8"))
        assert result.word_count == file_words

    def test_email_draft_path_exists(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
        ):
            result = run_pipeline(cfg, csv, week_ending=FIXED_DATE)
        assert result.email_draft_path.exists()

    def test_note_path_exists(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
        ):
            result = run_pipeline(cfg, csv, week_ending=FIXED_DATE)
        assert result.note_path.exists()

    def test_result_themes_match_generated_themes(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        themes = make_themes()
        with (
            patch("phase5_integration.pipeline.generate_themes", return_value=themes),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
        ):
            result = run_pipeline(cfg, csv, week_ending=FIXED_DATE)
        assert result.themes is themes

    def test_send_email_false_does_not_call_smtp(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
            patch("phase5_integration.pipeline._send_email") as mock_se,
        ):
            run_pipeline(cfg, csv, send_email=False, week_ending=FIXED_DATE)
        mock_se.assert_not_called()

    def test_send_email_true_calls_smtp(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
            patch("phase5_integration.pipeline._send_email") as mock_se,
        ):
            run_pipeline(cfg, csv, send_email=True, week_ending=FIXED_DATE)
        mock_se.assert_called_once()

    def test_theme_count_error_propagates(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes",
                  side_effect=ThemeCountError("bad theme count")),
        ):
            with pytest.raises(ThemeCountError):
                run_pipeline(cfg, csv, week_ending=FIXED_DATE)

    def test_note_filename_contains_week_ending(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
        ):
            result = run_pipeline(cfg, csv, week_ending=FIXED_DATE)
        assert "2026-03-22" in result.note_path.name

    def test_draft_filename_contains_week_ending(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg = make_config(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
        ):
            result = run_pipeline(cfg, csv, week_ending=FIXED_DATE)
        assert "2026-03-22" in result.email_draft_path.name


# ── main() / CLI tests ────────────────────────────────────────────────────────


class TestMain:
    def test_missing_reviews_file_exits_code_1(self, tmp_path):
        missing = str(tmp_path / "nonexistent.csv")
        with pytest.raises(SystemExit) as exc:
            main(["--reviews", missing])
        assert exc.value.code == 1

    def test_theme_count_error_exits_code_1(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        with (
            patch("phase5_integration.pipeline.generate_themes",
                  side_effect=ThemeCountError("bad count")),
            pytest.raises(SystemExit) as exc,
        ):
            main(["--reviews", str(csv)])
        assert exc.value.code == 1

    def test_successful_run_exits_code_0(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg_patch = PipelineConfig(
            notes_dir=tmp_path / "notes",
            emails_dir=tmp_path / "emails",
        )
        with (
            patch("phase5_integration.pipeline.PipelineConfig.from_env", return_value=cfg_patch),
            patch("phase5_integration.pipeline.generate_themes", return_value=make_themes()),
            patch("phase5_integration.pipeline.assign_themes", return_value=[]),
            patch("phase5_integration.pipeline.generate_actions", return_value=_SAMPLE_ACTIONS),
            pytest.raises(SystemExit) as exc,
        ):
            main(["--reviews", str(csv)])
        assert exc.value.code == 0

    def test_weeks_flag_overrides_config(self, tmp_path):
        csv = make_reviews_csv(tmp_path)
        cfg_patch = PipelineConfig(
            notes_dir=tmp_path / "notes",
            emails_dir=tmp_path / "emails",
        )
        captured_config = []

        def capture_pipeline(config, reviews_path, **kw):
            captured_config.append(config)
            raise SystemExit(0)

        with (
            patch("phase5_integration.pipeline.PipelineConfig.from_env", return_value=cfg_patch),
            patch("phase5_integration.pipeline.run_pipeline", side_effect=capture_pipeline),
            pytest.raises(SystemExit),
        ):
            main(["--reviews", str(csv), "--weeks", "6"])

        assert captured_config[0].review_weeks == 6
