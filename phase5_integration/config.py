"""
Phase 5 — Central Pipeline Configuration.

PipelineConfig is a dataclass that centralises all tuneable parameters.
Values can be overridden at runtime via environment variables (loaded by
the pipeline CLI) or by constructing the dataclass directly in code.

Public API
----------
PipelineConfig          — dataclass with sensible defaults
PipelineConfig.from_env() → PipelineConfig  — reads from os.environ
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class PipelineConfig:
    """
    Central configuration for the Groww App Reviews pipeline.

    Attributes
    ----------
    review_weeks   : int   — how many weeks of reviews to include (default 10)
    max_themes     : int   — maximum themes the LLM may return (default 5)
    note_max_words : int   — hard word-count cap on the weekly note (default 250)
    groq_model     : str   — Groq model identifier
    notes_dir      : Path  — directory for generated .md note files
    emails_dir     : Path  — directory for .eml draft files
    """

    review_weeks: int = 10
    max_themes: int = 5
    note_max_words: int = 250
    groq_model: str = "llama-3.1-8b-instant"
    notes_dir: Path = field(default_factory=lambda: Path("output/notes"))
    emails_dir: Path = field(default_factory=lambda: Path("output/emails"))

    @classmethod
    def from_env(cls) -> PipelineConfig:
        """
        Construct a PipelineConfig from environment variables.

        Variables read (with defaults):
          REVIEW_WEEKS   (10)
          MAX_THEMES     (5)
          NOTE_MAX_WORDS (250)
          GROQ_MODEL     (llama-3.1-8b-instant)
        """
        return cls(
            review_weeks=int(os.getenv("REVIEW_WEEKS", "10")),
            max_themes=int(os.getenv("MAX_THEMES", "5")),
            note_max_words=int(os.getenv("NOTE_MAX_WORDS", "250")),
            groq_model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
        )
