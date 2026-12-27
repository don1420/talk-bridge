"""Background translation manager and stale-result protection."""
from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from .base import TranslationEngine
from .text_buffer import TextBuffer

LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class TranslationResult:
    original: str
    translated: str
    generation: int
    segment_id: int | None = None
    final: bool = False


@dataclass(frozen=True)
class TranslationError:
    message: str
    generation: int
    segment_id: int | None = None
    final: bool = False


class TranslationManager:
    """Translate recognition updates outside the GTK thread."""

    def __init__(
        self,
        engine: TranslationEngine,
        callback: Callable[[TranslationResult | TranslationError], None],
        source_lang: str = 'en',
        target_lang: str = 'uk',
        debounce: float = 0.8,
        max_wait: float = 1.5,
    ) -> None:
        self.engine = engine
        self.callback = callback
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.debounce = debounce
        self.max_wait = max_wait
        self.enabled = False
        self._condition = threading.Condition()
        self._latest: tuple[int, int | None, str, bool] | None = None
        self._generation = 0
        self._stopping = False
        self._thread = threading.Thread(target=self._run, name='translation', daemon=True)
        self._thread.start()

    def set_enabled(self, enabled: bool) -> None:
        with self._condition:
            self.enabled = enabled
            self._generation += 1
            self._latest = None
            self._condition.notify_all()

    def update(self, text: str, segment_id: int | None = None, final: bool = False) -> int | None:
        with self._condition:
            if not self.enabled:
                return None
            self._generation += 1
            generation = self._generation
            self._latest = (generation, segment_id, text, final)
            self._condition.notify_all()
            return generation

    def stop(self) -> None:
        with self._condition:
            self._stopping = True
            self._condition.notify_all()
        self._thread.join(timeout=3)

    def _run(self) -> None:
        buffer = TextBuffer()
        while True:
            with self._condition:
                while self._latest is None and not self._stopping:
                    self._condition.wait()
                if self._stopping:
                    return
                generation, segment_id, text, final = self._latest
                self._latest = None

            delay = self.debounce
            deadline = time.monotonic() + delay
            max_deadline = time.monotonic() + self.max_wait
            while True:
                with self._condition:
                    if self._latest is not None:
                        generation, segment_id, text, final = self._latest
                        self._latest = None
                        delay = 0.15 if buffer.is_complete(text) or buffer.is_long(text) else self.debounce
                        deadline = time.monotonic() + delay
                    remaining = min(deadline, max_deadline) - time.monotonic()
                    if remaining <= 0:
                        break
                    self._condition.wait(remaining)

            unit = buffer.update(text, segment_id, force=final)
            if unit is None:
                continue
            try:
                translated = self.engine.translate(unit, self.source_lang, self.target_lang)
            except Exception:
                LOG.exception('Translation failed')
                with self._condition:
                    current = self._generation
                if generation == current:
                    self.callback(TranslationError(
                        'Translation unavailable. Original captions remain active.',
                        generation,
                        segment_id,
                        final,
                    ))
                continue
            with self._condition:
                current = self._generation
            if generation == current:
                self.callback(TranslationResult(unit, translated, generation, segment_id, final))
