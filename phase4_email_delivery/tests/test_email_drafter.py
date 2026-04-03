"""
Tests for phase4_email_delivery.email_drafter

PIILeakError and draft_email are tested with mocked env vars — no real SMTP.
"""

import os
from datetime import date
from unittest.mock import patch

import pytest

from phase4_email_delivery.email_drafter import PIILeakError, draft_email

# ── Fixtures ──────────────────────────────────────────────────────────────────

FIXED_DATE = date(2026, 3, 22)

SAMPLE_NOTE = """\
## Weekly App Pulse — 2026-03-22

### Top Themes
1. **Login Issues** — 40 reviews
2. **App Performance** — 30 reviews
3. **Positive Experience** — 20 reviews

### What Users Are Saying
> "Cannot log in with OTP not arriving on my phone"
> "App freezes on the mutual fund page every single time"
> "Great investment app with accurate portfolio tracking always"

### 3 Things to Consider
- Fix OTP delivery to reduce login drop-off
- Optimise mutual fund page rendering speed
- Highlight positive features in onboarding flow\
"""

_ENV = {
    "EMAIL_FROM": "sender@example.com",
    "EMAIL_TO": "receiver@example.com",
}


def _draft(note: str = SAMPLE_NOTE, week_ending: date = FIXED_DATE):
    with patch.dict(os.environ, _ENV):
        return draft_email(note, week_ending=week_ending)


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestDraftEmail:
    def test_subject_has_correct_format(self):
        msg = _draft()
        assert msg["Subject"] == "Weekly App Pulse — w/e 2026-03-22"

    def test_subject_contains_week_ending_date(self):
        msg = _draft(week_ending=date(2025, 6, 15))
        assert "2025-06-15" in msg["Subject"]

    def test_contains_text_plain_part(self):
        msg = _draft()
        content_types = [part.get_content_type() for part in msg.walk()]
        assert "text/plain" in content_types

    def test_contains_text_html_part(self):
        msg = _draft()
        content_types = [part.get_content_type() for part in msg.walk()]
        assert "text/html" in content_types

    def test_from_header_set_from_env(self):
        msg = _draft()
        assert msg["From"] == "sender@example.com"

    def test_to_header_set_from_env(self):
        msg = _draft()
        assert msg["To"] == "receiver@example.com"

    def test_note_content_appears_in_plain_body(self):
        msg = _draft()
        plain = msg.get_body(preferencelist=("plain",))
        assert plain is not None
        assert "Login Issues" in plain.get_content()

    def test_note_content_appears_in_html_body(self):
        msg = _draft()
        html = msg.get_body(preferencelist=("html",))
        assert html is not None
        assert "Login Issues" in html.get_content()

    def test_html_part_contains_html_tags(self):
        msg = _draft()
        html = msg.get_body(preferencelist=("html",))
        assert html is not None
        content = html.get_content()
        assert "<html>" in content or "<h2>" in content

    def test_pii_email_address_raises_pii_leak_error(self):
        note_with_email = SAMPLE_NOTE + "\nContact: user@evil.com for help"
        with pytest.raises(PIILeakError):
            _draft(note=note_with_email)

    def test_pii_phone_number_raises_pii_leak_error(self):
        note_with_phone = SAMPLE_NOTE + "\nCall +91 9876543210 for support"
        with pytest.raises(PIILeakError):
            _draft(note=note_with_phone)

    def test_clean_note_does_not_raise(self):
        """A note with no PII must not raise PIILeakError."""
        _draft()  # should not raise

    def test_week_ending_defaults_to_today(self):
        from datetime import date as _date

        today = _date.today().isoformat()
        with patch.dict(os.environ, _ENV):
            msg = draft_email(SAMPLE_NOTE)
        assert today in msg["Subject"]

    def test_week_ending_accepts_string(self):
        with patch.dict(os.environ, _ENV):
            msg = draft_email(SAMPLE_NOTE, week_ending="2026-01-05")
        assert "2026-01-05" in msg["Subject"]
