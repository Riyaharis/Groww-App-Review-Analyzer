"""
Phase 4 — Email Delivery.

Public API
----------
from phase4_email_delivery.email_drafter import PIILeakError, draft_email
from phase4_email_delivery.email_sender  import save_draft, send_email
"""

from phase4_email_delivery.email_drafter import PIILeakError, draft_email
from phase4_email_delivery.email_sender import save_draft, send_email

__all__ = ["PIILeakError", "draft_email", "save_draft", "send_email"]
