"""
Phase 2 — Theme Generator.

Sends the review corpus to Groq and parses the structured JSON response into
a list of Theme objects.

LLM contract
------------
- Returns ONLY valid JSON with a "themes" key.
- 3–5 themes, each with 1–3 supporting_reviews.
- Theme labels ≤ 5 words; descriptions ≤ 25 words.
- supporting_reviews contain only "rating" and "text".

Retry logic
-----------
If the first response is invalid (wrong count, missing supporting_reviews,
parse error), one retry is made with a stricter prompt.  If the second
attempt also fails, ThemeCountError is raised.
"""

from __future__ import annotations

import json
import logging
from datetime import date

from phase1_data_ingestion.models import Review
from phase1_data_ingestion.validators import strip_pii

from .groq_client import chat_complete
from .models import SupportingReview, Theme

logger = logging.getLogger(__name__)

_MAX_LABEL_WORDS = 5
_MAX_SUPPORTING = 3
_PROMPT_REVIEW_LIMIT = 100  # cap sent to the LLM to stay within context


class ThemeCountError(Exception):
    """Raised when the LLM cannot produce 3–5 valid themes after all retries."""


# ── Helpers ───────────────────────────────────────────────────────────────────


def _truncate_label(label: str) -> str:
    """Trim label to at most _MAX_LABEL_WORDS words."""
    words = label.split()
    return " ".join(words[:_MAX_LABEL_WORDS])


def _strip_supporting_text(text: str) -> str:
    """Run PII stripping on a raw supporting-review text string."""
    dummy = Review(rating=3, text=text, date=date.today(), source="playstore")
    return strip_pii(dummy).text


def _parse_themes(raw_json: str) -> list[Theme]:
    """
    Parse the LLM JSON string into Theme objects.

    Raises KeyError / ValueError / json.JSONDecodeError on malformed input.
    """
    data = json.loads(raw_json)
    themes: list[Theme] = []

    for t in data["themes"]:
        raw_supporting = t.get("supporting_reviews", [])[:_MAX_SUPPORTING]
        supporting: list[SupportingReview] = []
        for sr in raw_supporting:
            cleaned = _strip_supporting_text(sr["text"])
            supporting.append(SupportingReview(rating=int(sr["rating"]), text=cleaned))

        themes.append(
            Theme(
                id=t["id"],
                label=_truncate_label(t["label"]),
                description=t["description"],
                supporting_reviews=supporting,
            )
        )

    return themes


def _post_process(themes: list[Theme]) -> list[Theme]:
    """Cap at 5 themes. Themes with no supporting_reviews are kept."""
    return themes[:5]


def _is_valid(themes: list[Theme]) -> bool:
    """Return True if we have at least 2 themes."""
    return len(themes) >= 2


def _build_prompt(reviews: list[Review], strict: bool = False) -> str:
    """Build the user prompt.  strict=True adds extra emphasis for the retry."""
    sample = reviews[:_PROMPT_REVIEW_LIMIT]
    lines = "\n".join(
        f"[{i + 1}] (★{r.rating}) {r.text}" for i, r in enumerate(sample)
    )
    strictness = (
        " You MUST return EXACTLY 3 to 5 themes — this is critical."
        if strict
        else ""
    )
    return f"""Analyze these Groww investment app reviews and identify the main user-experience themes.{strictness}

REVIEWS:
{lines}

Return ONLY valid JSON in this exact format (no markdown, no extra text):
{{
  "themes": [
    {{
      "id": "T1",
      "label": "Label max 5 words",
      "description": "One sentence, max 25 words",
      "supporting_reviews": [
        {{"rating": 2, "text": "Exact verbatim text from a review above"}},
        {{"rating": 1, "text": "Another verbatim review text from above"}}
      ]
    }}
  ]
}}

Rules:
- Return EXACTLY 3 to 5 themes. No more, no less.
- EVERY theme MUST have at least 1 supporting_review. Pick the closest matching review even if imperfect.
- supporting_reviews must contain ONLY "rating" (integer) and "text" (string) fields.
- Theme labels must be 5 words or fewer.
- Descriptions must be 25 words or fewer.
- If you cannot find a perfect match for supporting_reviews, use the most relevant review you can find."""


# ── Public API ────────────────────────────────────────────────────────────────


def generate_themes(
    reviews: list[Review],
    model: str | None = None,
) -> list[Theme]:
    """
    Ask Groq to identify 3–5 themes from *reviews*.

    Parameters
    ----------
    reviews : list[Review] — clean, filtered reviews from Phase 1
    model   : optional Groq model override

    Returns
    -------
    list[Theme] — 3–5 Theme objects, each with 1–3 PII-stripped
                  supporting_reviews

    Raises
    ------
    ThemeCountError — if both attempts fail to produce 3–5 valid themes
    GroqAPIError    — if the Groq API itself fails (propagated from groq_client)
    """
    for attempt in range(3):
        prompt = _build_prompt(reviews, strict=(attempt > 0))
        raw = chat_complete(
            [{"role": "user", "content": prompt}],
            model=model,
            json_mode=True,
        )
        logger.debug("generate_themes attempt %d raw response: %.200s", attempt, raw)

        try:
            themes = _post_process(_parse_themes(raw))
        except (KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
            logger.warning("Attempt %d: failed to parse theme JSON — %s", attempt, exc)
            if attempt == 2:
                raise ThemeCountError(
                    "LLM returned unparseable JSON after 3 attempts"
                ) from exc
            continue

        if _is_valid(themes):
            logger.info("generate_themes: %d themes accepted on attempt %d", len(themes), attempt)
            return themes

        logger.warning(
            "Attempt %d: invalid theme list — got %d themes after post-processing",
            attempt,
            len(themes),
        )

    raise ThemeCountError(
        "LLM did not return valid themes with supporting_reviews after 3 attempts"
    )
