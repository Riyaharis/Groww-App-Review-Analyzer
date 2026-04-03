"""
Phase 3 — Action Generator.

Calls Groq (via phase2 groq_client) to produce exactly 3 plain-text action
ideas derived from the top themes.

LLM contract
------------
Prompt instructs: "Return ONLY a JSON array of exactly 3 strings."
Response is parsed as a JSON list; leading bullet/number markers are stripped.
If the list does not contain exactly 3 items, ActionCountError is raised.

Public API
----------
generate_actions(themes, model=None) → list[str]
"""

from __future__ import annotations

import json
import logging
import re

from phase2_theme_analysis.groq_client import chat_complete
from phase2_theme_analysis.models import Theme

logger = logging.getLogger(__name__)

_BULLET_RE = re.compile(r"^(?:[\-\*\u2022]\s+|\d+\.\s+)")  # -, *, •, or "1. "


class ActionCountError(Exception):
    """Raised when the LLM does not return exactly 3 action ideas."""


# ── Helpers ───────────────────────────────────────────────────────────────────


def _strip_bullet(text: str) -> str:
    """Remove leading bullet or numbered-list markers from *text*."""
    return _BULLET_RE.sub("", text.strip())


def _parse_actions(raw: str) -> list[str]:
    """
    Parse the LLM response string into a list of action strings.

    Tries a direct JSON parse first; falls back to extracting the first
    JSON array found anywhere in the response text.

    Raises
    ------
    ActionCountError — if no valid JSON array can be extracted
    """
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        # Attempt to extract a JSON array from free-form text
        match = re.search(r"\[.*?\]", raw, re.DOTALL)
        if not match:
            raise ActionCountError("LLM response contains no JSON array")
        try:
            parsed = json.loads(match.group())
        except json.JSONDecodeError as exc:
            raise ActionCountError(
                f"Failed to parse JSON array from LLM response: {exc}"
            ) from exc

    if not isinstance(parsed, list):
        raise ActionCountError(
            f"LLM returned non-list JSON: {type(parsed).__name__}"
        )

    return [_strip_bullet(str(item)) for item in parsed]


def _build_prompt(themes: list[Theme]) -> str:
    top = sorted(themes, key=lambda t: t.review_count, reverse=True)[:5]
    lines = "\n".join(f"- {t.label}: {t.description}" for t in top)
    return f"""You are a product analyst. Given these user-experience themes from app reviews, suggest exactly 3 concrete, actionable improvements the product team should prioritise.

THEMES:
{lines}

Return ONLY a JSON array of exactly 3 strings. Each string is one action idea.
Example: ["Fix login flow to reduce drop-off", "Improve app load times", "Add clearer error messages"]

Rules:
- Return EXACTLY 3 action ideas. No more, no less.
- Each action must be a plain string (no bullet markers, no numbering, no markdown).
- Keep each action concise (15 words or fewer)."""


# ── Public API ────────────────────────────────────────────────────────────────


def generate_actions(
    themes: list[Theme],
    model: str | None = None,
) -> list[str]:
    """
    Ask Groq for exactly 3 actionable improvement ideas.

    Parameters
    ----------
    themes : list[Theme] — themes from Phase 2 (review_count populated)
    model  : optional Groq model override

    Returns
    -------
    list[str] — exactly 3 plain-string action ideas

    Raises
    ------
    ActionCountError — if the LLM does not return exactly 3 items
    GroqAPIError     — propagated from groq_client on API failure
    """
    prompt = _build_prompt(themes)
    raw = chat_complete(
        [{"role": "user", "content": prompt}],
        model=model,
        json_mode=False,
    )
    logger.debug("generate_actions raw response: %.200s", raw)

    actions = _parse_actions(raw)

    if len(actions) != 3:
        raise ActionCountError(
            f"LLM returned {len(actions)} action(s); expected exactly 3"
        )

    logger.info("generate_actions: %d actions generated", len(actions))
    return actions
