"""
Tests for phase1_data_ingestion.validators

Language detection (langdetect) is mocked throughout so tests are:
  - Deterministic (langdetect is stochastic)
  - Fast (no model loading for every test)
  - Isolated (no external dependency in CI)
"""

import pytest
from datetime import date, timedelta
from unittest.mock import patch

from phase1_data_ingestion.models import Review
from phase1_data_ingestion.validators import (
    apply_all_filters,
    filter_by_date_window,
    filter_emoji_only,
    filter_non_english,
    filter_short_reviews,
    is_emoji_only,
    strip_pii,
    validate_schema,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

def make_review(
    rating: int = 4,
    text: str = "This is a perfectly valid review text",
    days_ago: int = 10,
    source: str = "playstore",
) -> Review:
    return Review(
        rating=rating,
        text=text,
        date=date.today() - timedelta(days=days_ago),
        source=source,
    )


# ── validate_schema ───────────────────────────────────────────────────────────

class TestValidateSchema:
    def test_valid_review_passes(self):
        assert validate_schema(make_review()) is True

    def test_rating_zero_fails(self):
        r = make_review()
        object.__setattr__(r, "rating", 0)
        assert validate_schema(r) is False

    def test_rating_six_fails(self):
        r = make_review()
        object.__setattr__(r, "rating", 6)
        assert validate_schema(r) is False

    def test_empty_text_fails(self):
        r = make_review(text="")
        assert validate_schema(r) is False

    def test_whitespace_only_text_fails(self):
        r = make_review(text="   ")
        assert validate_schema(r) is False

    def test_invalid_source_fails(self):
        r = make_review()
        object.__setattr__(r, "source", "twitter")
        assert validate_schema(r) is False

    def test_all_star_ratings_pass(self):
        for star in range(1, 6):
            assert validate_schema(make_review(rating=star)) is True

    def test_appstore_source_passes(self):
        assert validate_schema(make_review(source="appstore")) is True


# ── strip_pii ─────────────────────────────────────────────────────────────────

class TestStripPii:
    def test_email_is_redacted(self):
        r = make_review(text="Contact me at user@example.com for feedback")
        assert "[REDACTED]" in strip_pii(r).text
        assert "user@example.com" not in strip_pii(r).text

    def test_phone_number_is_redacted(self):
        r = make_review(text="Call support at +91 98765 43210 for help")
        result = strip_pii(r).text
        assert "[REDACTED]" in result
        assert "98765" not in result

    def test_username_word_is_redacted(self):
        r = make_review(text="My username is visible in the profile section")
        result = strip_pii(r).text
        assert "[REDACTED]" in result
        assert "username" not in result

    def test_clean_text_unchanged(self):
        original = "Great app, very smooth and fast transactions"
        r = make_review(text=original)
        assert strip_pii(r).text == original

    def test_returns_new_review_object(self):
        r = make_review(text="Reach me at foo@bar.com for queries")
        r2 = strip_pii(r)
        assert r2 is not r
        assert r.text != r2.text  # original unchanged

    def test_multiple_pii_in_same_text(self):
        r = make_review(text="Email foo@bar.com or call +91 99999 88888 thanks")
        result = strip_pii(r).text
        assert "foo@bar.com" not in result
        assert "99999" not in result

    def test_username_case_insensitive(self):
        r = make_review(text="My Username is shown on the leaderboard here")
        result = strip_pii(r).text
        assert "Username" not in result


# ── filter_by_date_window ─────────────────────────────────────────────────────

class TestFilterByDateWindow:
    def test_review_inside_window_is_kept(self):
        recent = make_review(days_ago=30)
        result = filter_by_date_window([recent], weeks=10)
        assert len(result) == 1

    def test_review_outside_window_is_dropped(self):
        old = make_review(days_ago=100)  # > 10 weeks
        result = filter_by_date_window([old], weeks=10)
        assert len(result) == 0

    def test_review_exactly_on_cutoff_is_kept(self):
        cutoff_review = make_review(days_ago=70)  # exactly 10 weeks
        result = filter_by_date_window([cutoff_review], weeks=10)
        assert len(result) == 1

    def test_empty_list_returns_empty(self):
        assert filter_by_date_window([], weeks=10) == []

    def test_custom_week_window(self):
        r8w = make_review(days_ago=50)   # inside 8-week window
        r13w = make_review(days_ago=92)  # outside 8-week window
        result = filter_by_date_window([r8w, r13w], weeks=8)
        assert len(result) == 1
        assert result[0] is r8w

    def test_mixed_returns_only_recent(self):
        recent = make_review(days_ago=5)
        old = make_review(days_ago=200)
        result = filter_by_date_window([recent, old], weeks=10)
        assert result == [recent]


# ── filter_short_reviews ──────────────────────────────────────────────────────

class TestFilterShortReviews:
    def test_review_with_7_words_is_kept(self):
        r = make_review(text="This app is really quite good")
        # 6 words — should be dropped
        assert len(filter_short_reviews([r], min_words=7)) == 0

    def test_review_with_exactly_7_words_is_kept(self):
        r = make_review(text="The app crashes on my older phone")
        assert len(filter_short_reviews([r], min_words=7)) == 1

    def test_review_with_8_words_is_kept(self):
        r = make_review(text="I really enjoy using this app every day")
        assert len(filter_short_reviews([r], min_words=7)) == 1

    def test_single_word_is_dropped(self):
        r = make_review(text="Good")
        assert filter_short_reviews([r], min_words=7) == []

    def test_empty_list_returns_empty(self):
        assert filter_short_reviews([], min_words=7) == []

    def test_custom_min_words(self):
        r = make_review(text="Ok app good")
        assert len(filter_short_reviews([r], min_words=3)) == 1
        assert len(filter_short_reviews([r], min_words=4)) == 0

    def test_mixed_lengths(self):
        short = make_review(text="Bad app")
        long_ = make_review(text="This application has many great features I love")
        result = filter_short_reviews([short, long_], min_words=7)
        assert result == [long_]


# ── is_emoji_only / filter_emoji_only ─────────────────────────────────────────

class TestEmojiFilter:
    def test_emoji_only_text_detected(self):
        assert is_emoji_only("😭😭😭") is True

    def test_emoji_with_spaces_detected(self):
        assert is_emoji_only("  🔥 🚀  ") is True

    def test_text_with_emoji_not_detected(self):
        assert is_emoji_only("Great app 😊 works perfectly") is False

    def test_plain_text_not_detected(self):
        assert is_emoji_only("This is a normal review text") is False

    def test_empty_string_not_detected(self):
        # Empty string has no emojis — not emoji-only
        assert is_emoji_only("") is False

    def test_emoji_only_review_is_dropped(self):
        r = make_review(text="🚀💸📈")
        assert filter_emoji_only([r]) == []

    def test_text_plus_emoji_review_is_kept(self):
        r = make_review(text="Awesome trading app 🚀 love the UI")
        assert filter_emoji_only([r]) == [r]

    def test_empty_list_returns_empty(self):
        assert filter_emoji_only([]) == []

    def test_mixed_reviews(self):
        emoji_r = make_review(text="😭😤😡")
        text_r = make_review(text="Good app overall very smooth experience")
        result = filter_emoji_only([emoji_r, text_r])
        assert result == [text_r]


# ── filter_non_english ────────────────────────────────────────────────────────

class TestFilterNonEnglish:
    def test_english_review_is_kept(self):
        with patch("phase1_data_ingestion.validators.detect", return_value="en"):
            r = make_review(text="This is an English review about the app")
            result = filter_non_english([r])
            assert result == [r]

    def test_hindi_review_is_dropped(self):
        with patch("phase1_data_ingestion.validators.detect", return_value="hi"):
            r = make_review(text="यह एप्लिकेशन बहुत अच्छी है और उपयोगी है")
            result = filter_non_english([r])
            assert result == []

    def test_tamil_review_is_dropped(self):
        with patch("phase1_data_ingestion.validators.detect", return_value="ta"):
            r = make_review(text="இந்த பயன்பாடு மிகவும் பயனுள்ளதாக உள்ளது")
            result = filter_non_english([r])
            assert result == []

    def test_detection_failure_drops_review(self):
        from langdetect import LangDetectException
        with patch(
            "phase1_data_ingestion.validators.detect",
            side_effect=LangDetectException(0, "failed"),
        ):
            r = make_review(text="some ambiguous text here")
            result = filter_non_english([r])
            assert result == []

    def test_empty_list_returns_empty(self):
        assert filter_non_english([]) == []

    def test_mixed_language_list(self):
        with patch(
            "phase1_data_ingestion.validators.detect",
            side_effect=["en", "hi", "en"],
        ):
            en1 = make_review(text="Good app for daily investment tracking")
            hi = make_review(text="मुझे यह ऐप बहुत पसंद है वाकई में")
            en2 = make_review(text="Excellent interface and smooth navigation here")
            result = filter_non_english([en1, hi, en2])
            assert result == [en1, en2]


# ── apply_all_filters ─────────────────────────────────────────────────────────

class TestApplyAllFilters:
    """Integration test for the full filter pipeline."""

    def _make_valid(self, text="This app is fantastic and I love using it daily") -> Review:
        return make_review(text=text, days_ago=20)

    def test_valid_english_review_passes_all_filters(self):
        with patch("phase1_data_ingestion.validators.detect", return_value="en"):
            result = apply_all_filters([self._make_valid()])
            assert len(result) == 1

    def test_old_review_is_dropped(self):
        with patch("phase1_data_ingestion.validators.detect", return_value="en"):
            old = make_review(days_ago=200)
            result = apply_all_filters([old], weeks=10)
            assert len(result) == 0

    def test_short_review_is_dropped(self):
        with patch("phase1_data_ingestion.validators.detect", return_value="en"):
            short = make_review(text="Bad app", days_ago=5)
            result = apply_all_filters([short], min_words=7)
            assert len(result) == 0

    def test_emoji_only_review_is_dropped(self):
        with patch("phase1_data_ingestion.validators.detect", return_value="en"):
            emoji = make_review(text="😭🔥💸", days_ago=5)
            result = apply_all_filters([emoji])
            assert len(result) == 0

    def test_non_english_review_is_dropped(self):
        with patch("phase1_data_ingestion.validators.detect", return_value="hi"):
            non_en = make_review(days_ago=5)
            result = apply_all_filters([non_en])
            assert len(result) == 0

    def test_pii_is_stripped_in_final_output(self):
        with patch("phase1_data_ingestion.validators.detect", return_value="en"):
            r = make_review(
                text="Email the developer at dev@example.com for help and support",
                days_ago=5,
            )
            result = apply_all_filters([r])
            assert len(result) == 1
            assert "dev@example.com" not in result[0].text
            assert "[REDACTED]" in result[0].text

    def test_empty_input_returns_empty(self):
        assert apply_all_filters([]) == []

    def test_all_filters_applied_in_order(self):
        """Mix of reviews that should fail at different stages."""
        with patch(
            "phase1_data_ingestion.validators.detect",
            side_effect=["en"],  # only one call expected (others filtered earlier)
        ):
            old = make_review(days_ago=200)
            short = make_review(text="Too short", days_ago=5)
            emoji = make_review(text="😭😭😭", days_ago=5)
            valid = self._make_valid()

            result = apply_all_filters([old, short, emoji, valid], weeks=10, min_words=7)
            assert len(result) == 1
            assert result[0].text == valid.text
