"""
Tests for phase2_theme_analysis.groq_client

The Groq SDK client is mocked throughout so tests are:
  - Fast (no real HTTP calls)
  - Isolated (no GROQ_API_KEY required)
  - Deterministic
"""

import pytest
from unittest.mock import MagicMock, patch

import groq as _groq

from phase2_theme_analysis.groq_client import GroqAPIError, chat_complete


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_completion(content: str) -> MagicMock:
    """Build a mock Groq ChatCompletion response with the given content."""
    resp = MagicMock()
    resp.choices[0].message.content = content
    return resp


def _make_status_error(status_code: int, message: str = "error") -> _groq.APIStatusError:
    """
    Create an APIStatusError instance without a real httpx.Response.

    Uses __new__ to bypass __init__ (which requires httpx.Response), then
    manually sets the attributes that groq_client reads.
    """
    err = Exception.__new__(_groq.APIStatusError)
    err.status_code = status_code
    err.message = message
    return err


def _make_timeout_error() -> _groq.APITimeoutError:
    """Create an APITimeoutError without a real httpx.Request."""
    return Exception.__new__(_groq.APITimeoutError)


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestChatComplete:
    def test_successful_response_returns_string(self):
        with patch("phase2_theme_analysis.groq_client.Groq") as MockGroq:
            MockGroq.return_value.chat.completions.create.return_value = (
                _make_completion('{"themes": []}')
            )
            result = chat_complete([{"role": "user", "content": "test"}])
        assert result == '{"themes": []}'

    def test_json_mode_sets_response_format(self):
        with patch("phase2_theme_analysis.groq_client.Groq") as MockGroq:
            MockGroq.return_value.chat.completions.create.return_value = (
                _make_completion("{}")
            )
            chat_complete([{"role": "user", "content": "test"}], json_mode=True)
            kw = MockGroq.return_value.chat.completions.create.call_args.kwargs
        assert kw.get("response_format") == {"type": "json_object"}

    def test_json_mode_false_omits_response_format(self):
        with patch("phase2_theme_analysis.groq_client.Groq") as MockGroq:
            MockGroq.return_value.chat.completions.create.return_value = (
                _make_completion("{}")
            )
            chat_complete([{"role": "user", "content": "test"}], json_mode=False)
            kw = MockGroq.return_value.chat.completions.create.call_args.kwargs
        assert "response_format" not in kw

    def test_http_401_raises_groq_api_error(self):
        with patch("phase2_theme_analysis.groq_client.Groq") as MockGroq:
            MockGroq.return_value.chat.completions.create.side_effect = (
                _make_status_error(401, "Invalid API key")
            )
            with pytest.raises(GroqAPIError):
                chat_complete([{"role": "user", "content": "test"}])

    def test_http_429_raises_groq_api_error_with_rate_limit_message(self):
        with patch("phase2_theme_analysis.groq_client.Groq") as MockGroq, \
             patch("phase2_theme_analysis.groq_client.time.sleep"):
            MockGroq.return_value.chat.completions.create.side_effect = (
                _make_status_error(429, "Too many requests")
            )
            with pytest.raises(GroqAPIError, match="[Rr]ate limit"):
                chat_complete([{"role": "user", "content": "test"}])

    def test_timeout_raises_groq_api_error(self):
        with patch("phase2_theme_analysis.groq_client.Groq") as MockGroq:
            MockGroq.return_value.chat.completions.create.side_effect = (
                _make_timeout_error()
            )
            with pytest.raises(GroqAPIError, match="[Tt]imed? ?[Oo]ut|[Tt]imeout"):
                chat_complete([{"role": "user", "content": "test"}])

    def test_custom_model_is_passed_to_sdk(self):
        with patch("phase2_theme_analysis.groq_client.Groq") as MockGroq:
            MockGroq.return_value.chat.completions.create.return_value = (
                _make_completion("{}")
            )
            chat_complete(
                [{"role": "user", "content": "test"}],
                model="mixtral-8x7b-32768",
            )
            kw = MockGroq.return_value.chat.completions.create.call_args.kwargs
        assert kw["model"] == "mixtral-8x7b-32768"
