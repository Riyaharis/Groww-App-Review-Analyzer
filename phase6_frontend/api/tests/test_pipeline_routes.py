"""
Tests for Phase 6 — Pipeline API routes.

Test cases:
1. POST /api/run with valid CSV returns 202 with run_id
2. POST /api/run with invalid file type returns 422
3. GET /api/status returns "running" while pipeline thread active
4. GET /api/status returns "done" with full RunResponse after completion
5. GET /api/status returns 404 for unknown run_id
6. POST /api/send-email returns "sent" when SMTP mock succeeds
7. POST /api/send-email returns "draft_saved" when SMTP mock fails
"""

from __future__ import annotations

import io
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from phase6_frontend.api.main import app
import phase6_frontend.api.routes.pipeline as pipeline_module

client = TestClient(app)


# ── Sample data ───────────────────────────────────────────────────────────────

SAMPLE_CSV_CONTENT = (
    "reviewId,content,score,at\n"
    "r1,Great app for investing,5,2025-01-10\n"
    "r2,Sometimes crashes on login,2,2025-01-12\n"
)

SAMPLE_RUN_RESPONSE = {
    "run_id": "test-run-id-done",
    "week_ending": "2025-01-15",
    "review_count": 42,
    "themes": [
        {
            "id": "T1",
            "label": "App Stability",
            "description": "Users report frequent crashes",
            "review_count": 20,
            "supporting_reviews": [
                {"rating": 2, "text": "App crashes on login"},
                {"rating": 1, "text": "Very buggy experience"},
            ],
        }
    ],
    "note_md": "## Weekly Pulse\n\nSome themes identified.",
    "note_path": "output/notes/pulse_2025-01-15.md",
    "word_count": 120,
}


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_csv_upload(content: str = SAMPLE_CSV_CONTENT, filename: str = "reviews.csv"):
    """Return (files, data) suitable for TestClient.post(..., files=..., data=...)."""
    files = {"file": (filename, io.BytesIO(content.encode()), "text/csv")}
    data = {"weeks": "10"}
    return files, data


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestRunEndpoint:
    """POST /api/run tests."""

    def test_run_valid_csv_returns_202_with_run_id(self):
        """POST /api/run with a valid CSV file returns 202 with run_id and status running."""
        files, data = _make_csv_upload()

        # Patch asyncio.create_task to avoid actually starting the background pipeline
        with patch("phase6_frontend.api.routes.pipeline.asyncio.create_task"):
            response = client.post("/api/run", files=files, data=data)

        assert response.status_code == 202
        body = response.json()
        assert "run_id" in body
        assert body["status"] == "running"
        assert len(body["run_id"]) > 0

    def test_run_invalid_file_type_returns_422(self):
        """POST /api/run with a .txt file returns 422."""
        files = {"file": ("reviews.txt", io.BytesIO(b"some text"), "text/plain")}
        data = {"weeks": "10"}

        response = client.post("/api/run", files=files, data=data)

        assert response.status_code == 422

    def test_run_valid_json_returns_202(self):
        """POST /api/run with a valid JSON file also returns 202."""
        json_content = '[{"reviewId":"r1","content":"Good","score":5,"at":"2025-01-10"}]'
        files = {"file": ("reviews.json", io.BytesIO(json_content.encode()), "application/json")}
        data = {"weeks": "10"}

        with patch("phase6_frontend.api.routes.pipeline.asyncio.create_task"):
            response = client.post("/api/run", files=files, data=data)

        assert response.status_code == 202
        body = response.json()
        assert body["status"] == "running"


class TestStatusEndpoint:
    """GET /api/status/{run_id} tests."""

    def test_status_returns_running_while_active(self):
        """GET /api/status returns 'running' when the run is active."""
        run_id = "test-run-running-123"
        pipeline_module._RUNS[run_id] = {
            "status": "running",
            "progress_pct": 30,
            "result": None,
            "error": None,
            "draft_path": None,
        }

        try:
            response = client.get(f"/api/status/{run_id}")
            assert response.status_code == 200
            body = response.json()
            assert body["run_id"] == run_id
            assert body["status"] == "running"
            assert body["progress_pct"] == 30
            assert body["result"] is None
        finally:
            pipeline_module._RUNS.pop(run_id, None)

    def test_status_done_has_full_result(self):
        """GET /api/status returns 'done' with full RunResponse after completion."""
        run_id = "test-run-id-done"
        pipeline_module._RUNS[run_id] = {
            "status": "done",
            "progress_pct": 100,
            "result": SAMPLE_RUN_RESPONSE,
            "error": None,
            "draft_path": "output/emails/pulse_2025-01-15.eml",
        }

        try:
            response = client.get(f"/api/status/{run_id}")
            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "done"
            assert body["progress_pct"] == 100
            assert body["result"] is not None
            assert body["result"]["run_id"] == run_id
            assert body["result"]["review_count"] == 42
            assert len(body["result"]["themes"]) == 1
            assert body["result"]["themes"][0]["label"] == "App Stability"
        finally:
            pipeline_module._RUNS.pop(run_id, None)

    def test_status_404_for_unknown_run_id(self):
        """GET /api/status returns 404 for an unknown run_id."""
        response = client.get("/api/status/nonexistent-run-id-xyz")
        assert response.status_code == 404


class TestSendEmailEndpoint:
    """POST /api/send-email tests."""

    def _setup_done_run(self, run_id: str) -> None:
        """Pre-populate _RUNS with a done run."""
        pipeline_module._RUNS[run_id] = {
            "status": "done",
            "progress_pct": 100,
            "result": SAMPLE_RUN_RESPONSE,
            "error": None,
            "draft_path": "output/emails/pulse_2025-01-15.eml",
        }

    def test_send_email_returns_sent_when_smtp_succeeds(self):
        """POST /api/send-email returns 'sent' when SMTP mock succeeds."""
        run_id = "test-email-run-sent"
        self._setup_done_run(run_id)

        mock_msg = MagicMock()
        mock_msg.__getitem__ = MagicMock(return_value="test@example.com")

        try:
            with (
                patch("phase6_frontend.api.routes.pipeline.draft_email", return_value=mock_msg),
                patch("phase6_frontend.api.routes.pipeline.send_email") as mock_send,
            ):
                mock_send.return_value = None  # success, no exception

                response = client.post(
                    "/api/send-email",
                    json={"run_id": run_id},
                )

            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "sent"
            assert "draft_path" in body
        finally:
            pipeline_module._RUNS.pop(run_id, None)

    def test_send_email_returns_draft_saved_when_smtp_fails(self):
        """POST /api/send-email returns 'draft_saved' when SMTP mock raises."""
        run_id = "test-email-run-draft"
        self._setup_done_run(run_id)

        mock_msg = MagicMock()
        mock_msg.__getitem__ = MagicMock(return_value="test@example.com")

        try:
            with (
                patch("phase6_frontend.api.routes.pipeline.draft_email", return_value=mock_msg),
                patch(
                    "phase6_frontend.api.routes.pipeline.send_email",
                    side_effect=Exception("SMTP connection refused"),
                ),
            ):
                response = client.post(
                    "/api/send-email",
                    json={"run_id": run_id},
                )

            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "draft_saved"
            assert "draft_path" in body
        finally:
            pipeline_module._RUNS.pop(run_id, None)
