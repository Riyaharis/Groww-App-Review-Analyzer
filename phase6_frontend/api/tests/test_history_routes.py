"""
Tests for Phase 6 — History API routes.

Test cases:
1. GET /api/history returns list of past runs
2. GET /api/history/{run_id} returns full result
3. GET /api/history/{run_id} returns 404 for unknown id
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from phase6_frontend.api.main import app
import phase6_frontend.api.routes.history as history_module

client = TestClient(app)


SAMPLE_RUN_DATA = {
    "status": "done",
    "progress_pct": 100,
    "error": None,
    "draft_path": "output/emails/pulse_2025-01-15.eml",
    "result": {
        "run_id": "history-test-run-001",
        "week_ending": "2025-01-15",
        "review_count": 55,
        "themes": [
            {
                "id": "T1",
                "label": "UI Issues",
                "description": "Users report interface problems",
                "review_count": 25,
                "supporting_reviews": [
                    {"rating": 2, "text": "Interface is confusing"},
                ],
            },
            {
                "id": "T2",
                "label": "Performance",
                "description": "App loads slowly",
                "review_count": 30,
                "supporting_reviews": [
                    {"rating": 3, "text": "Loading times are long"},
                ],
            },
        ],
        "note_md": "## Weekly Pulse\n\nTwo themes identified.",
        "note_path": "output/notes/pulse_2025-01-15.md",
        "word_count": 150,
    },
}


class TestHistoryRoutes:
    """Tests for GET /api/history and GET /api/history/{run_id}."""

    def test_get_history_returns_list_of_runs(self, tmp_path: Path):
        """GET /api/history returns a list of HistoryEntry objects."""
        # Write a run JSON file to a temp directory
        run_file = tmp_path / "history-test-run-001.json"
        run_file.write_text(json.dumps(SAMPLE_RUN_DATA), encoding="utf-8")

        with patch.object(history_module, "_RUNS_OUTPUT_DIR", tmp_path):
            response = client.get("/api/history")

        assert response.status_code == 200
        body = response.json()
        assert isinstance(body, list)
        assert len(body) == 1

        entry = body[0]
        assert entry["run_id"] == "history-test-run-001"
        assert entry["week_ending"] == "2025-01-15"
        assert entry["review_count"] == 55
        assert entry["theme_count"] == 2
        assert entry["note_path"] == "output/notes/pulse_2025-01-15.md"

    def test_get_history_entry_returns_full_result(self, tmp_path: Path):
        """GET /api/history/{run_id} returns the full RunResponse."""
        run_id = "history-test-run-001"
        run_file = tmp_path / f"{run_id}.json"
        run_file.write_text(json.dumps(SAMPLE_RUN_DATA), encoding="utf-8")

        with patch.object(history_module, "_RUNS_OUTPUT_DIR", tmp_path):
            response = client.get(f"/api/history/{run_id}")

        assert response.status_code == 200
        body = response.json()
        assert body["run_id"] == run_id
        assert body["week_ending"] == "2025-01-15"
        assert body["review_count"] == 55
        assert len(body["themes"]) == 2
        assert body["word_count"] == 150
        assert body["note_md"] == "## Weekly Pulse\n\nTwo themes identified."

    def test_get_history_entry_404_for_unknown_id(self, tmp_path: Path):
        """GET /api/history/{run_id} returns 404 when the run does not exist."""
        with patch.object(history_module, "_RUNS_OUTPUT_DIR", tmp_path):
            response = client.get("/api/history/nonexistent-run-id-abc")

        assert response.status_code == 404

    def test_get_history_empty_when_no_runs(self, tmp_path: Path):
        """GET /api/history returns empty list when no runs exist."""
        with patch.object(history_module, "_RUNS_OUTPUT_DIR", tmp_path):
            response = client.get("/api/history")

        assert response.status_code == 200
        assert response.json() == []
