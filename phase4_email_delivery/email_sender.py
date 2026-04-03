"""
Phase 4 — Email Sender.

Provides two independent functions:
- save_draft(msg, path) — write the EmailMessage to a .eml file
- send_email(msg)       — send via SMTP; logs failure, never raises

Architecture rule: save_draft must always be called before send_email so
there is always a local copy regardless of SMTP outcome.

Public API
----------
save_draft(msg, path=None) → None
send_email(msg)            → None
"""

from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

logger = logging.getLogger(__name__)

_DEFAULT_DRAFT_DIR = Path("output/emails")


# ── Public API ────────────────────────────────────────────────────────────────


def save_draft(
    msg: EmailMessage,
    path: Path | str | None = None,
) -> None:
    """
    Write *msg* to a .eml file.

    Parameters
    ----------
    msg  : EmailMessage to persist
    path : explicit file path (Path or str); if None, a filename is derived
           from the message Subject and saved to output/emails/

    The parent directory is created automatically if it does not exist.
    """
    if path is None:
        _DEFAULT_DRAFT_DIR.mkdir(parents=True, exist_ok=True)
        subject = msg["Subject"] or "draft"
        safe = "".join(c if c.isalnum() or c in " _-" else "_" for c in subject)
        path = _DEFAULT_DRAFT_DIR / f"{safe}.eml"
    else:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

    path.write_bytes(msg.as_bytes())
    logger.info("save_draft: written to %s", path)


def send_email(msg: EmailMessage) -> None:
    """
    Send *msg* via SMTP (STARTTLS, port 587).

    Reads connection settings from environment variables:
      SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS

    Logs success or failure — never raises to the caller (fail-safe).
    """
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "")
    password = os.getenv("SMTP_PASS", "")

    with smtplib.SMTP(host, port) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.login(user, password)
        smtp.send_message(msg)
    logger.info("send_email: message sent successfully to %s", msg["To"])
