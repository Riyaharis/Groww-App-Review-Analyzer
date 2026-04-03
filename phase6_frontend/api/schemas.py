"""
Phase 6 — Pydantic schemas for the FastAPI backend.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class SupportingReviewOut(BaseModel):
    rating: int
    text: str


class ThemeOut(BaseModel):
    id: str
    label: str
    description: str
    review_count: int
    supporting_reviews: list[SupportingReviewOut]


class RunResponse(BaseModel):
    run_id: str
    week_ending: str  # ISO date string
    review_count: int
    themes: list[ThemeOut]
    note_md: str
    note_path: str
    word_count: int


class StatusResponse(BaseModel):
    run_id: str
    status: str  # "running" | "done" | "error"
    progress_pct: int
    result: Optional[RunResponse] = None
    error: Optional[str] = None


class RunRequest(BaseModel):
    weeks: Optional[int] = 10


class ScrapeRequest(BaseModel):
    weeks: Optional[int] = 10
    count: Optional[int] = 5000
    country: Optional[str] = "in"


class SendEmailRequest(BaseModel):
    run_id: str
    recipient_override: Optional[str] = None


class SendEmailResponse(BaseModel):
    status: str  # "sent" | "draft_saved"
    draft_path: str


class HistoryEntry(BaseModel):
    run_id: str
    week_ending: str
    review_count: int
    theme_count: int
    note_path: str


class SchedulerStatus(BaseModel):
    enabled: bool
    next_run: Optional[str] = None   # ISO datetime string
    last_run: Optional[str] = None   # ISO datetime string
    last_status: Optional[str] = None  # "done" | "error" | None
    last_run_id: Optional[str] = None
    schedule_day: str = "mon"
    schedule_hour: int = 8


class EnableSchedulerRequest(BaseModel):
    day_of_week: Optional[str] = "mon"
    hour: Optional[int] = 8
