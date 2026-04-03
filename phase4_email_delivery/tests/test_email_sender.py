"""
Tests for phase4_email_delivery.email_sender

smtplib.SMTP is mocked throughout — no real network calls.
"""

import logging
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from phase4_email_delivery.email_sender import save_draft, send_email

# ── Helpers ───────────────────────────────────────────────────────────────────

_SMTP_ENV = {
    "SMTP_HOST": "smtp.example.com",
    "SMTP_PORT": "587",
    "SMTP_USER": "user@example.com",
    "SMTP_PASS": "s3cret",
}


def make_msg() -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = "Weekly App Pulse — w/e 2026-03-22"
    msg["From"] = "sender@example.com"
    msg["To"] = "receiver@example.com"
    msg.set_content("Test note body content here.")
    return msg


# ── save_draft tests ──────────────────────────────────────────────────────────


class TestSaveDraft:
    def test_writes_file_to_given_path(self, tmp_path):
        path = tmp_path / "draft.eml"
        save_draft(make_msg(), path=path)
        assert path.exists()

    def test_written_file_has_eml_content(self, tmp_path):
        path = tmp_path / "draft.eml"
        save_draft(make_msg(), path=path)
        content = path.read_bytes()
        assert b"Subject:" in content
        assert b"Weekly App Pulse" in content

    def test_written_file_is_nonzero_size(self, tmp_path):
        path = tmp_path / "draft.eml"
        save_draft(make_msg(), path=path)
        assert path.stat().st_size > 0

    def test_parent_directory_created_if_missing(self, tmp_path):
        nested = tmp_path / "deep" / "nested"
        path = nested / "draft.eml"
        assert not nested.exists()
        save_draft(make_msg(), path=path)
        assert path.exists()

    def test_default_path_uses_output_emails(self, tmp_path, monkeypatch):
        """When path=None the file lands in output/emails/ (or override via monkeypatch)."""
        import phase4_email_delivery.email_sender as module

        original = module._DEFAULT_DRAFT_DIR
        module._DEFAULT_DRAFT_DIR = tmp_path
        try:
            save_draft(make_msg())
        finally:
            module._DEFAULT_DRAFT_DIR = original
        eml_files = list(tmp_path.glob("*.eml"))
        assert len(eml_files) == 1

    def test_default_filename_derived_from_subject(self, tmp_path, monkeypatch):
        import phase4_email_delivery.email_sender as module

        original = module._DEFAULT_DRAFT_DIR
        module._DEFAULT_DRAFT_DIR = tmp_path
        try:
            save_draft(make_msg())
        finally:
            module._DEFAULT_DRAFT_DIR = original
        eml_files = list(tmp_path.glob("*.eml"))
        assert eml_files[0].suffix == ".eml"


# ── send_email tests ──────────────────────────────────────────────────────────


class TestSendEmail:
    def _mock_smtp(self):
        """Return a patch context for smtplib.SMTP."""
        return patch("phase4_email_delivery.email_sender.smtplib.SMTP")

    def test_calls_smtp_login_with_credentials(self):
        with patch.dict(os.environ, _SMTP_ENV), self._mock_smtp() as MockSMTP:
            instance = MockSMTP.return_value.__enter__.return_value
            send_email(make_msg())
        instance.login.assert_called_once_with("user@example.com", "s3cret")

    def test_calls_send_message(self):
        with patch.dict(os.environ, _SMTP_ENV), self._mock_smtp() as MockSMTP:
            instance = MockSMTP.return_value.__enter__.return_value
            send_email(make_msg())
        instance.send_message.assert_called_once()

    def test_calls_starttls_before_login(self):
        with patch.dict(os.environ, _SMTP_ENV), self._mock_smtp() as MockSMTP:
            instance = MockSMTP.return_value.__enter__.return_value
            call_order = []
            instance.starttls.side_effect = lambda: call_order.append("starttls")
            instance.login.side_effect = lambda u, p: call_order.append("login")
            send_email(make_msg())
        assert call_order.index("starttls") < call_order.index("login")

    def test_smtp_exception_does_not_raise(self):
        with patch.dict(os.environ, _SMTP_ENV), self._mock_smtp() as MockSMTP:
            MockSMTP.side_effect = smtplib.SMTPException("Connection refused")
            send_email(make_msg())  # must not raise

    def test_smtp_failure_is_logged_as_error(self, caplog):
        with patch.dict(os.environ, _SMTP_ENV), self._mock_smtp() as MockSMTP, \
             caplog.at_level(logging.ERROR, logger="phase4_email_delivery.email_sender"):
            MockSMTP.side_effect = smtplib.SMTPException("Connection refused")
            send_email(make_msg())
        assert any("failed" in r.message.lower() for r in caplog.records)

    def test_smtp_uses_env_host_and_port(self):
        env = {**_SMTP_ENV, "SMTP_HOST": "mail.custom.com", "SMTP_PORT": "465"}
        with patch.dict(os.environ, env), self._mock_smtp() as MockSMTP:
            MockSMTP.return_value.__enter__.return_value  # trigger context
            send_email(make_msg())
        MockSMTP.assert_called_once_with("mail.custom.com", 465)


# ── Draft-before-send ordering ────────────────────────────────────────────────


class TestDraftBeforeSend:
    def test_draft_file_exists_before_send_is_called(self, tmp_path):
        """
        Architecture rule: save_draft must be called before send_email so a
        local copy always exists regardless of SMTP outcome.

        This test simulates the correct call order and verifies the draft is
        present on disk before the SMTP attempt begins.
        """
        draft_path = tmp_path / "draft.eml"
        msg = make_msg()

        draft_written_before_send = []

        def _check_draft(*args, **kwargs):
            draft_written_before_send.append(draft_path.exists())
            raise smtplib.SMTPException("Simulated failure")

        with patch.dict(os.environ, _SMTP_ENV), \
             patch("phase4_email_delivery.email_sender.smtplib.SMTP",
                   side_effect=_check_draft):
            save_draft(msg, path=draft_path)
            send_email(msg)  # will "fail" but draft is already on disk

        assert draft_path.exists(), "Draft file must exist after save_draft"
        assert draft_written_before_send == [True], \
            "Draft must be written before SMTP is attempted"
