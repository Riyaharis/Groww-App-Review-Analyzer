"""
LLM client with Groq primary + Gemini fallback.

Call flow
---------
1. Try Groq (llama-3.1-8b-instant by default) with exponential back-off on 429.
2. If Groq is still rate-limited after _MAX_RETRIES, automatically fall back to
   Google Gemini (gemini-1.5-flash) if GEMINI_API_KEY is set.
3. If neither works, raise GroqAPIError.

Environment variables
---------------------
GROQ_API_KEY    — required for Groq
GROQ_MODEL      — optional Groq model override (default: llama-3.1-8b-instant)
GEMINI_API_KEY  — optional; enables Gemini fallback
GEMINI_MODEL    — optional Gemini model override (default: gemini-1.5-flash)
"""

import logging
import os
import time

import groq as _groq
from groq import Groq

logger = logging.getLogger(__name__)

_MAX_RETRIES = 3       # retry attempts on Groq 429
_BACKOFF_BASE = 1.5    # seconds; doubles each retry (1.5, 2.25, 3.4)


class GroqAPIError(Exception):
    """Raised when all LLM providers fail."""


# ── Gemini helper ─────────────────────────────────────────────────────────────

def _chat_complete_gemini(messages: list[dict], json_mode: bool = False) -> str:
    """
    Send *messages* to Gemini and return the text response.

    Converts the OpenAI-style messages list to a single prompt string,
    since all callers use a single user message.
    """
    try:
        import google.generativeai as genai
    except ImportError:
        raise GroqAPIError(
            "google-generativeai is not installed. "
            "Run: pip install google-generativeai"
        )

    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        raise GroqAPIError("GEMINI_API_KEY not set — cannot fall back to Gemini.")

    genai.configure(api_key=api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    # Flatten messages to a single prompt (all callers use one user message)
    prompt = "\n".join(
        m["content"] for m in messages if m.get("role") != "system"
    )

    generation_config = {}
    if json_mode:
        generation_config["response_mime_type"] = "application/json"

    model = genai.GenerativeModel(model_name)
    response = model.generate_content(prompt, generation_config=generation_config)
    return response.text


# ── Public API ────────────────────────────────────────────────────────────────

def chat_complete(
    messages: list[dict],
    model: str | None = None,
    json_mode: bool = False,
) -> str:
    """
    Send *messages* to Groq; fall back to Gemini on rate-limit.

    Parameters
    ----------
    messages   : list of ``{"role": ..., "content": ...}`` dicts
    model      : Groq model ID; falls back to GROQ_MODEL env var,
                 then ``"llama-3.1-8b-instant"``
    json_mode  : when True, requests JSON output from the model

    Returns
    -------
    str -- the raw content string from the first choice

    Raises
    ------
    GroqAPIError -- when both Groq (after retries) and Gemini fail
    """
    client = Groq(api_key=os.getenv("GROQ_API_KEY", ""))
    _model = model or os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    kw: dict = {"messages": messages, "model": _model}
    if json_mode:
        kw["response_format"] = {"type": "json_object"}

    groq_rate_limited = False

    for attempt in range(_MAX_RETRIES + 1):
        try:
            resp = client.chat.completions.create(**kw)
            return resp.choices[0].message.content

        except _groq.APIStatusError as exc:
            msg = getattr(exc, "message", str(exc))
            status = getattr(exc, "status_code", None)

            if status == 429 and attempt < _MAX_RETRIES:
                wait = _BACKOFF_BASE ** (attempt + 1)
                logger.warning(
                    "Groq rate limited (429) on attempt %d/%d — retrying in %.0fs",
                    attempt + 1, _MAX_RETRIES, wait,
                )
                time.sleep(wait)
                continue

            if status == 429:
                logger.warning(
                    "Groq rate limit exhausted after %d retries — trying Gemini fallback",
                    _MAX_RETRIES,
                )
                groq_rate_limited = True
                break

            raise GroqAPIError(f"Groq API error {status}: {msg}") from exc

        except _groq.APITimeoutError as exc:
            raise GroqAPIError("Groq API request timed out") from exc

    if groq_rate_limited:
        try:
            result = _chat_complete_gemini(messages, json_mode=json_mode)
            logger.info("Gemini fallback succeeded.")
            return result
        except Exception as gemini_exc:
            raise GroqAPIError(
                f"Both Groq (rate limited) and Gemini failed: {gemini_exc}"
            ) from gemini_exc

    raise GroqAPIError("chat_complete exhausted all retries unexpectedly")
