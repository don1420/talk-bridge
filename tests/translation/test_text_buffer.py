"""Text buffer behavior."""
from __future__ import annotations

import unittest

from nowcaption.translation import TextBuffer


class TextBufferTests(unittest.TestCase):
    def test_it_deduplicates_identical_recognition_updates(self):
        buffer = TextBuffer()
        self.assertEqual(buffer.update('Hello world'), 'Hello world')
        self.assertIsNone(buffer.update('Hello world'))

    def test_it_normalizes_whitespace_and_detects_complete_sentences(self):
        buffer = TextBuffer()
        self.assertEqual(buffer.update('  Hello   world. '), 'Hello world.')
        self.assertTrue(buffer.is_complete('Hello world.'))
        self.assertFalse(buffer.is_complete('Hello world'))

    def test_it_marks_long_text_as_a_translation_unit(self):
        self.assertTrue(TextBuffer.is_long('x' * 120))
        self.assertFalse(TextBuffer.is_long('x' * 119))


if __name__ == '__main__':
    unittest.main(verbosity=2)
