"""
Tests for phase3_note_generation.action_generator

chat_complete is mocked throughout — no real Groq calls.
"""

import json
from unittest.mock import patch

import pytest

from phase2_theme_analysis.models import SupportingReview, Theme
from phase3_note_generation.action_generator import ActionCountError, generate_actions


# ── Helpers ───────────────────────────────────────────────────────────────────


def make_themes() -> list[Theme]:
    return [
        Theme(
            id="T1", label="Login Issues",
            description="Users cannot authenticate.",
            supporting_reviews=[SupportingReview(rating=1, text="Cannot login at all")],
            review_count=40,
        ),
        Theme(
            id="T2", label="App Performance",
            description="App is slow and crashes.",
            supporting_reviews=[SupportingReview(rating=2, text="App is very slow")],
            review_count=30,
        ),
        Theme(
            id="T3", label="Positive Experience",
            description="Happy and satisfied users.",
            supporting_reviews=[SupportingReview(rating=5, text="Great app overall")],
            review_count=20,
        ),
    ]


def _actions_json(actions: list[str]) -> str:
    return json.dumps(actions)


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestGenerateActions:
    def test_valid_3_actions_parsed_correctly(self):
        resp = _actions_json(["Fix login flow", "Improve load times", "Add offline mode"])
        with patch(
            "phase3_note_generation.action_generator.chat_complete", return_value=resp
        ):
            actions = generate_actions(make_themes())
        assert len(actions) == 3
        assert actions[0] == "Fix login flow"
        assert actions[1] == "Improve load times"
        assert actions[2] == "Add offline mode"

    def test_2_actions_raises_action_count_error(self):
        resp = _actions_json(["Fix login flow", "Improve load times"])
        with patch(
            "phase3_note_generation.action_generator.chat_complete", return_value=resp
        ):
            with pytest.raises(ActionCountError):
                generate_actions(make_themes())

    def test_4_actions_raises_action_count_error(self):
        resp = _actions_json(["A", "B", "C", "D"])
        with patch(
            "phase3_note_generation.action_generator.chat_complete", return_value=resp
        ):
            with pytest.raises(ActionCountError):
                generate_actions(make_themes())

    def test_actions_are_plain_strings_bullet_stripped(self):
        """Leading dash, asterisk, and bullet markers must be removed."""
        resp = _actions_json(["- Fix login flow", "* Improve load times", "\u2022 Add offline mode"])
        with patch(
            "phase3_note_generation.action_generator.chat_complete", return_value=resp
        ):
            actions = generate_actions(make_themes())
        assert actions[0] == "Fix login flow"
        assert actions[1] == "Improve load times"
        assert actions[2] == "Add offline mode"

    def test_numbered_list_prefix_stripped(self):
        """Leading numbered-list markers like '1. ' must be removed."""
        resp = _actions_json(["1. Fix login flow", "2. Improve load times", "3. Add offline mode"])
        with patch(
            "phase3_note_generation.action_generator.chat_complete", return_value=resp
        ):
            actions = generate_actions(make_themes())
        assert not actions[0][0].isdigit()

    def test_no_real_api_called(self):
        """Ensure the Groq client is never invoked during unit tests."""
        resp = _actions_json(["Fix login", "Speed up app", "Add dark mode"])
        with patch(
            "phase3_note_generation.action_generator.chat_complete", return_value=resp
        ) as mock_cc:
            generate_actions(make_themes())
        mock_cc.assert_called_once()

    def test_unparseable_json_raises_action_count_error(self):
        with patch(
            "phase3_note_generation.action_generator.chat_complete",
            return_value="not json at all >>>",
        ):
            with pytest.raises(ActionCountError):
                generate_actions(make_themes())

    def test_non_list_json_raises_action_count_error(self):
        """LLM returns a JSON object instead of an array."""
        resp = json.dumps({"actions": ["A", "B", "C"]})
        with patch(
            "phase3_note_generation.action_generator.chat_complete", return_value=resp
        ):
            with pytest.raises(ActionCountError):
                generate_actions(make_themes())

    def test_returns_list_of_strings(self):
        resp = _actions_json(["Fix login flow", "Speed up app", "Better support"])
        with patch(
            "phase3_note_generation.action_generator.chat_complete", return_value=resp
        ):
            actions = generate_actions(make_themes())
        assert all(isinstance(a, str) for a in actions)
