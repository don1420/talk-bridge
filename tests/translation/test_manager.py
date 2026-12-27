"""Background translation manager behavior."""
from __future__ import annotations

import queue
import threading
import time
import unittest

from nowcaption.translation import TranslationError, TranslationManager, TranslationResult


class FakeEngine:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail

    def initialize(self) -> None:
        pass

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if self.fail:
            raise RuntimeError('test failure')
        return f'{source_lang}->{target_lang}: {text}'

    def is_available(self) -> bool:
        return True

    def get_supported_languages(self) -> tuple[tuple[str, str], ...]:
        return (('en', 'uk'),)


class SlowEngine(FakeEngine):
    def __init__(self) -> None:
        self.started = threading.Event()
        self.release = threading.Event()

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        self.started.set()
        self.release.wait(timeout=1)
        return f'{source_lang}->{target_lang}: {text}'


class TranslationManagerTests(unittest.TestCase):
    def setUp(self):
        self.events = queue.Queue()
        self.manager = TranslationManager(
            FakeEngine(),
            self.events.put,
            debounce=0.05,
        )

    def tearDown(self):
        self.manager.stop()

    def test_disabled_manager_does_not_translate(self):
        self.manager.update('Hello')
        time.sleep(0.1)
        with self.assertRaises(queue.Empty):
            self.events.get(timeout=0.05)

    def test_latest_text_wins_and_old_results_are_not_delivered(self):
        self.manager.set_enabled(True)
        self.manager.update('old')
        time.sleep(0.01)
        self.manager.update('new')
        event = self.events.get(timeout=1)
        self.assertIsInstance(event, TranslationResult)
        self.assertEqual(event.original, 'new')
        time.sleep(0.1)
        with self.assertRaises(queue.Empty):
            self.events.get(timeout=0.05)

    def test_translation_errors_are_isolated_and_user_friendly(self):
        self.manager.stop()
        self.manager = TranslationManager(FakeEngine(fail=True), self.events.put, debounce=0.01)
        self.manager.set_enabled(True)
        self.manager.update('Hello')
        event = self.events.get(timeout=1)
        self.assertIsInstance(event, TranslationError)
        self.assertIn('Original captions', event.message)

    def test_continuous_updates_still_translate_after_max_wait(self):
        self.manager.stop()
        self.manager = TranslationManager(
            FakeEngine(),
            self.events.put,
            debounce=1,
            max_wait=0.1,
        )
        self.manager.set_enabled(True)
        for text in ('Hello', 'Hello world', 'Hello world today'):
            self.manager.update(text)
            time.sleep(0.02)
        event = self.events.get(timeout=1)
        self.assertIsInstance(event, TranslationResult)
        self.assertEqual(event.original, 'Hello world today')

    def test_slow_old_translation_is_discarded_when_latest_arrives(self):
        self.manager.stop()
        engine = SlowEngine()
        self.manager = TranslationManager(engine, self.events.put, debounce=0.01)
        self.manager.set_enabled(True)
        self.manager.update('old')
        self.assertTrue(engine.started.wait(timeout=1))
        self.manager.update('new')
        engine.release.set()
        event = self.events.get(timeout=1)
        self.assertIsInstance(event, TranslationResult)
        self.assertEqual(event.original, 'new')
        time.sleep(0.1)
        with self.assertRaises(queue.Empty):
            self.events.get(timeout=0.05)

    def test_segment_versions_are_returned_with_results(self):
        self.manager.set_enabled(True)
        generation = self.manager.update('Hello', segment_id=7, final=True)
        event = self.events.get(timeout=1)
        self.assertIsInstance(event, TranslationResult)
        self.assertEqual(event.segment_id, 7)
        self.assertTrue(event.final)
        self.assertEqual(event.generation, generation)


if __name__ == '__main__':
    unittest.main(verbosity=2)
