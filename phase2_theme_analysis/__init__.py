"""
Phase 2 — Theme Analysis.

Public API
----------
generate_themes(reviews)          → list[Theme]
assign_themes(reviews, themes)    → list[ReviewWithTheme]

Exceptions
----------
GroqAPIError      — Groq API failure (HTTP error or timeout)
ThemeCountError   — LLM could not produce 3–5 valid themes after retries
"""

from .groq_client import GroqAPIError, chat_complete
from .models import ReviewWithTheme, SupportingReview, Theme
from .theme_generator import ThemeCountError, generate_themes
from .theme_grouper import assign_themes

__all__ = [
    "GroqAPIError",
    "chat_complete",
    "ReviewWithTheme",
    "SupportingReview",
    "Theme",
    "ThemeCountError",
    "assign_themes",
    "generate_themes",
]
