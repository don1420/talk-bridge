"""Text buffer behavior."""
from __future__ import annotations

import unittest

from nowcaption.translation import TextBuffer


class TextBufferTests(unittest.TestCase):
    def test_it_deduplicates_identical_recognition_updates(self):
        buffer = TextBuffer()
        self.assertEqual(buffer.update('Hello world'), 'Hello world')
        self.assertIsNone(buffer.update('Hello world'))

    def test_it_deduplicates_within_a_segment_but_not_across_segments(self):
        buffer = TextBuffer()
        self.assertEqual(buffer.update('Hello world', segment_id=1), 'Hello world')
        self.assertIsNone(buffer.update('Hello world', segment_id=1))
        self.assertEqual(buffer.update('Hello world', segment_id=2), 'Hello world')

    def test_a_final_update_can_force_the_same_text_to_translate(self):
        buffer = TextBuffer()
        self.assertEqual(buffer.update('Hello world', segment_id=1), 'Hello world')
        self.assertEqual(
            buffer.update('Hello world', segment_id=1, force=True),
            'Hello world',
        )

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
