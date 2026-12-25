"""Debounced text buffering for continuously changing recognition output."""
from __future__ import annotations

import re

SENTENCE_END = re.compile(r'[.!?;。！？；]\s*$')


class TextBuffer:
    """Return a stable translation unit, without repeating identical text."""

    def __init__(self) -> None:
        self.last_text = ''

    def update(self, text: str) -> str | None:
        text = ' '.join(text.split())
        if not text or text == self.last_text:
            return None
        self.last_text = text
        return text

    @staticmethod
    def is_complete(text: str) -> bool:
        return bool(SENTENCE_END.search(text))

    @staticmethod
    def is_long(text: str, limit: int = 120) -> bool:
        return len(text) >= limit
