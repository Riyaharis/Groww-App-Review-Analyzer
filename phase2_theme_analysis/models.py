"""
Data models for Phase 2 — Theme Analysis.
"""

from dataclasses import dataclass, field

from phase1_data_ingestion.models import Review


@dataclass(frozen=True)
class SupportingReview:
    """
    A single verbatim review snippet that illustrates a theme.

    Attributes
    ----------
    rating : int  — star rating from the original review (1–5)
    text   : str  — PII-stripped review text
    """

    rating: int
    text: str


@dataclass
class Theme:
    """
    A theme cluster produced by the LLM from the review corpus.

    Attributes
    ----------
    id                 : str  — stable within a run (e.g. "T1")
    label              : str  — ≤ 5 words
    description        : str  — ≤ 25 words
    supporting_reviews : list[SupportingReview]  — 1–3 verbatim review snippets
    review_count       : int  — filled in by assign_themes; 0 until then
    """

    id: str
    label: str
    description: str
    supporting_reviews: list[SupportingReview]
    review_count: int = 0


@dataclass(frozen=True)
class ReviewWithTheme:
    """
    A Review paired with the theme ID assigned by the grouper.

    Attributes
    ----------
    review   : Review — the original Review object from Phase 1
    theme_id : str    — ID of the assigned Theme (e.g. "T1")
    """

    review: Review
    theme_id: str
