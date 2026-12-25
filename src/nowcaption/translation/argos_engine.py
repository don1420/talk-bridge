"""Argos Translate implementation of the translation engine interface."""
from __future__ import annotations

import logging

from .base import TranslationEngine

LOG = logging.getLogger(__name__)


class ArgosEngine(TranslationEngine):
    """Loads Argos resources lazily and reuses them for every translation."""

    def __init__(self) -> None:
        self._initialized = False

    def is_available(self) -> bool:
        try:
            import argostranslate.translate  # noqa: F401
        except ImportError:
            return False
        return True

    def initialize(self) -> None:
        if self._initialized:
            return
        try:
            from argostranslate import translate
        except ImportError as e:
            raise RuntimeError('Argos Translate is not installed') from e
        try:
            translate.get_installed_languages()
        except Exception as e:
            LOG.exception('Argos Translate could not initialize')
            raise RuntimeError('Argos Translate could not initialize') from e
        self._initialized = True

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if not text.strip():
            return ''
        self.initialize()
        try:
            from argostranslate import translate

            return translate.translate(text, source_lang, target_lang)
        except (AttributeError, OSError, RuntimeError) as e:
            LOG.exception('Argos translation failed')
            raise RuntimeError('Argos translation failed') from e

    def get_supported_languages(self) -> tuple[tuple[str, str], ...]:
        if not self.is_available():
            return ()
        try:
            from argostranslate import translate

            languages = translate.get_installed_languages()
            supported = []
            for source in languages:
                for target in source.translations_from:
                    if target.to_lang.code != source.code:
                        supported.append((source.code, target.to_lang.code))
            return tuple(sorted(set(supported)))
        except Exception:
            LOG.exception('Could not inspect installed Argos packages')
            return ()
