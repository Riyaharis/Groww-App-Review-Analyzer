"""
Phase 3 — Note Generation.

Exposes the main public symbols for callers (pipeline, tests).
"""

from .action_generator import ActionCountError, generate_actions
from .note_builder import build_note, word_count
from .quote_selector import select_quotes

__all__ = [
    "ActionCountError",
    "generate_actions",
    "build_note",
    "word_count",
    "select_quotes",
]
