"""Debounced text buffering for continuously changing recognition output."""
from __future__ import annotations

import re

SENTENCE_END = re.compile(r'[.!?;。！？；]\s*$')


class TextBuffer:
    """Return a stable translation unit, without repeating identical text."""

    def __init__(self) -> None:
        self.last_key: tuple[int | None, str] | None = None

    def update(
        self,
        text: str,
        segment_id: int | None = None,
        *,
        force: bool = False,
    ) -> str | None:
        text = ' '.join(text.split())
        key = (segment_id, text)
        if not text or (not force and key == self.last_key):
            return None
        self.last_key = key
        return text

    @staticmethod
    def is_complete(text: str) -> bool:
        return bool(SENTENCE_END.search(text))

    @staticmethod
    def is_long(text: str, limit: int = 120) -> bool:
        return len(text) >= limit
