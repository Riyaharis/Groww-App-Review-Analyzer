"""
Quick integration test for Phase 2 against the real Groq API.

Usage:
    py integration_test_phase2.py

Loads sample reviews from the fixture JSON, runs generate_themes + assign_themes
with the real API, and prints the results.  Rate-limit errors are reported clearly.
"""

import json
import logging
import os
import sys
import time
from datetime import date, datetime
from pathlib import Path

# Load .env manually (no python-dotenv required)
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    for line in _env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s — %(message)s")
logger = logging.getLogger("integration_test")

# ── Import project modules ────────────────────────────────────────────────────

from phase1_data_ingestion.models import Review
from phase2_theme_analysis.groq_client import GroqAPIError, chat_complete
from phase2_theme_analysis.theme_generator import ThemeCountError, generate_themes
from phase2_theme_analysis.theme_grouper import assign_themes

# ── Load fixture reviews ───────────────────────────────────────────────────────

FIXTURE = Path(__file__).parent / "phase2_theme_analysis/tests/fixtures/sample_reviews.json"

def load_reviews() -> list[Review]:
    raw = json.loads(FIXTURE.read_text())
    reviews = []
    for item in raw:
        reviews.append(
            Review(
                rating=item["rating"],
                text=item["text"],
                date=date.fromisoformat(item["date"]),
                source=item["source"],
            )
        )
    return reviews


# ── Integration steps ─────────────────────────────────────────────────────────

def step1_ping():
    """Fire a tiny request to confirm the API key works."""
    print("\n-- Step 1: API key ping --")
    t0 = time.time()
    result = chat_complete(
        [{"role": "user", "content": "Reply with the single word: OK"}],
        json_mode=False,
    )
    elapsed = time.time() - t0
    print(f"  Response ({elapsed:.1f}s): {result!r}")
    print("  PASS")


def step2_generate_themes(reviews: list[Review]):
    """Run generate_themes against the real API."""
    print("\n-- Step 2: generate_themes --")
    print(f"  Input: {len(reviews)} reviews")
    t0 = time.time()
    themes = generate_themes(reviews)
    elapsed = time.time() - t0
    print(f"  Done in {elapsed:.1f}s - got {len(themes)} themes:")
    for t in themes:
        sr_count = len(t.supporting_reviews)
        print(f"    [{t.id}] {t.label!r} - {t.description}")
        print(f"           {sr_count} supporting review(s)")
    print("  PASS")
    return themes


def step3_assign_themes(reviews: list[Review], themes):
    """Run assign_themes against the real API."""
    print("\n-- Step 3: assign_themes --")
    print(f"  Input: {len(reviews)} reviews, {len(themes)} themes")
    t0 = time.time()
    assignments = assign_themes(reviews, themes)
    elapsed = time.time() - t0
    print(f"  Done in {elapsed:.1f}s - {len(assignments)} ReviewWithTheme objects")
    print(f"  Coverage: {len(set(a.theme_id for a in assignments))} distinct themes used")
    for t in themes:
        print(f"    [{t.id}] {t.label!r} -> {t.review_count} reviews")
    # Sanity checks
    assert len(assignments) == len(reviews), "Output length mismatch!"
    assert all(a.theme_id for a in assignments), "Some assignments have empty theme_id!"
    valid_ids = {t.id for t in themes}
    assert all(a.theme_id in valid_ids for a in assignments), "Invalid theme_id found!"
    print("  PASS")
    return assignments


def step4_rate_limit_check(reviews: list[Review], themes):
    """
    Send 3 rapid consecutive requests to probe rate-limit behaviour.
    Only warns - does not fail - so you can see the actual Groq error.
    """
    print("\n-- Step 4: rapid-fire rate limit probe (3 quick requests) --")
    for i in range(1, 4):
        t0 = time.time()
        try:
            chat_complete(
                [{"role": "user", "content": f"Say PONG{i}"}],
                json_mode=False,
            )
            print(f"  Request {i}: OK ({time.time()-t0:.1f}s)")
        except GroqAPIError as exc:
            print(f"  Request {i}: GroqAPIError - {exc}")
        time.sleep(0.2)   # 200 ms between requests
    print("  Done.")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        print("ERROR: GROQ_API_KEY not set. Add it to .env.")
        sys.exit(1)
    print(f"GROQ_API_KEY: {key[:10]}…{key[-4:]}")
    print(f"GROQ_MODEL  : {os.getenv('GROQ_MODEL', 'llama3-8b-8192')} (default)")

    reviews = load_reviews()
    print(f"Loaded {len(reviews)} reviews from fixture.")

    try:
        step1_ping()
        time.sleep(1)          # polite gap between calls

        themes = step2_generate_themes(reviews)
        time.sleep(1)

        step3_assign_themes(reviews, themes)
        time.sleep(1)

        step4_rate_limit_check(reviews, themes)

        print("\n=== ALL STEPS PASSED ===")

    except GroqAPIError as exc:
        print(f"\nGroqAPIError: {exc}")
        sys.exit(2)
    except ThemeCountError as exc:
        print(f"\nThemeCountError: {exc}")
        sys.exit(3)
    except AssertionError as exc:
        print(f"\nAssertion failed: {exc}")
        sys.exit(4)


if __name__ == "__main__":
    main()
