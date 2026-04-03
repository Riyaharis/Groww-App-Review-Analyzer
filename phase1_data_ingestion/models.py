"""
Core data model for a single app-store review.

Title is intentionally excluded:
  - Adds no signal beyond review text.
  - May contain identifying phrases.
  - Absent from many App Store exports.
"""

from dataclasses import dataclass
from datetime import date


@dataclass
class Review:
    """
    Attributes
    ----------
    rating : int
        Star rating, 1–5 inclusive.
    text : str
        The review body. Never empty after ingestion.
    date : datetime.date
        Date the review was posted.
    source : str
        Origin store: ``"playstore"`` or ``"appstore"``.
    """

    rating: int
    text: str
    date: date
    source: str

    def __post_init__(self) -> None:
        if not isinstance(self.rating, int) or not (1 <= self.rating <= 5):
            raise ValueError(
                f"rating must be an integer between 1 and 5, got {self.rating!r}"
            )
        if self.source not in ("playstore", "appstore"):
            raise ValueError(
                f"source must be 'playstore' or 'appstore', got {self.source!r}"
            )
