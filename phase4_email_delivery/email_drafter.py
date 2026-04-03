"""
Phase 4 — Email Drafter.

Renders a Markdown weekly note into a multipart/alternative EmailMessage
(text/plain + text/html).  Performs a final PII check before building the
message and raises PIILeakError if an email address or phone number is found.

Public API
----------
draft_email(note_md, week_ending=None) → EmailMessage

Raises
------
PIILeakError — if PII detected in note_md
"""

from __future__ import annotations

import logging
import os
import re
from datetime import date
from email.message import EmailMessage

logger = logging.getLogger(__name__)

# ── PII patterns (mirrors phase1_data_ingestion/validators.py) ────────────────

_EMAIL_RE = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE,
)

_PHONE_RE = re.compile(
    r"(?<!\d)"
    r"(\+?[\d][\d\s\-().]{6,13}\d)"
    r"(?!\d)"
)

# Date patterns (YYYY-MM-DD, YYYY/MM/DD) are removed before phone-number
# matching to avoid false positives on dates embedded in the note header.
_DATE_RE = re.compile(r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b")


class PIILeakError(Exception):
    """Raised when PII is detected in the note body before sending."""


# ── PII check ─────────────────────────────────────────────────────────────────


def _check_pii(text: str) -> None:
    """Raise PIILeakError if *text* contains an email address or phone number."""
    if _EMAIL_RE.search(text):
        raise PIILeakError("Email address detected in note body before sending")
    # Remove date strings first so "2026-03-22" is not confused with a phone number
    text_no_dates = _DATE_RE.sub("", text)
    if _PHONE_RE.search(text_no_dates):
        raise PIILeakError("Phone number detected in note body before sending")


# ── Markdown → HTML (no external dependency) ──────────────────────────────────


def _markdown_to_html(md: str) -> str:
    """
    Convert a subset of Markdown (used in the weekly note template) to HTML.

    Handles: ## / ### headings, > blockquotes, - bullet items,
    numbered list items (1. …), **bold**, and blank-line separators.
    """
    html_lines: list[str] = []
    in_ul = False
    in_ol = False

    def _close_list() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            html_lines.append("</ul>")
            in_ul = False
        if in_ol:
            html_lines.append("</ol>")
            in_ol = False

    for raw_line in md.splitlines():
        line = raw_line.rstrip()

        if line.startswith("## "):
            _close_list()
            html_lines.append(f"<h2>{line[3:]}</h2>")

        elif line.startswith("### "):
            _close_list()
            html_lines.append(f"<h3>{line[4:]}</h3>")

        elif line.startswith("> "):
            _close_list()
            html_lines.append(f"<blockquote>{line[2:]}</blockquote>")

        elif line.startswith("- "):
            if in_ol:
                html_lines.append("</ol>")
                in_ol = False
            if not in_ul:
                html_lines.append("<ul>")
                in_ul = True
            html_lines.append(f"<li>{line[2:]}</li>")

        elif re.match(r"^\d+\.\s", line):
            if in_ul:
                html_lines.append("</ul>")
                in_ul = False
            if not in_ol:
                html_lines.append("<ol>")
                in_ol = True
            content = re.sub(r"^\d+\.\s+", "", line)
            html_lines.append(f"<li>{content}</li>")

        elif line == "":
            _close_list()
            html_lines.append("<br>")

        else:
            _close_list()
            html_lines.append(f"<p>{line}</p>")

    _close_list()

    body = "\n".join(html_lines)
    # Convert **bold** markers
    body = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", body)
    return f"<html><body>\n{body}\n</body></html>"


# ── Public API ────────────────────────────────────────────────────────────────


def draft_email(
    note_md: str,
    week_ending: date | str | None = None,
) -> EmailMessage:
    """
    Render *note_md* into a multipart/alternative EmailMessage.

    Parameters
    ----------
    note_md     : Markdown string (the weekly pulse note)
    week_ending : date or str (YYYY-MM-DD); defaults to today

    Returns
    -------
    EmailMessage with text/plain + text/html parts

    Raises
    ------
    PIILeakError — if an email address or phone number is found in note_md
    """
    _check_pii(note_md)

    if week_ending is None:
        week_ending = date.today()

    subject = f"Weekly App Pulse — w/e {week_ending}"
    from_addr = os.getenv("EMAIL_FROM", "")
    to_addr = os.getenv("EMAIL_TO", "")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg.set_content(note_md)                           # text/plain
    msg.add_alternative(_markdown_to_html(note_md), subtype="html")  # text/html

    logger.info("draft_email: drafted %r → %r", from_addr, to_addr)
    return msg
