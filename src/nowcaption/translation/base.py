"""Interfaces shared by the translation subsystem."""
from __future__ import annotations

from abc import ABC, abstractmethod


class TranslationEngine(ABC):
    """A replaceable, offline text translation engine."""

    @abstractmethod
    def initialize(self) -> None:
        """Load translation resources once."""

    @abstractmethod
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate text between two language codes."""

    @abstractmethod
    def is_available(self) -> bool:
        """Whether the engine's Python dependency is installed."""

    @abstractmethod
    def get_supported_languages(self) -> tuple[tuple[str, str], ...]:
        """The source/target language pairs available to the engine."""
