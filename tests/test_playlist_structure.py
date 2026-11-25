"""Malformed playlist structures should not discard valid following entries."""
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from load_hol_json.load_hol_json import load_hol_json


class PlaylistStructureTests(unittest.TestCase):
    def load(self, payload):
        output = io.StringIO()
        with redirect_stdout(output):
            elements = load_hol_json(io.StringIO(payload))
        return elements, output.getvalue()

    def test_non_object_entries_are_skipped(self):
        elements, log = self.load('[null, 4, [], {"type":"TestDisplayElement","duration":5}]')
        self.assertEqual(len(elements), 1)
        self.assertIn('element 1: expected an object', log)
        self.assertIn('element 2: expected an object', log)
        self.assertIn('element 3: expected an object', log)

    def test_missing_and_invalid_type_are_skipped(self):
        elements, log = self.load('[{}, {"type":5}, {"type":"TestDisplayElement","duration":5}]')
        self.assertEqual(len(elements), 1)
        self.assertIn('element 1: missing or invalid type', log)
        self.assertIn('element 2: missing or invalid type', log)

    def test_unknown_type_does_not_stop_following_entries(self):
        elements, log = self.load('[{"type":"FutureElement"}, {"type":"TestDisplayElement","duration":5}]')
        self.assertEqual(len(elements), 1)
        self.assertIn("unsupported element type 'FutureElement'", log)

    def test_malformed_test_entry_does_not_stop_following_entries(self):
        elements, log = self.load('[{"type":"TestDisplayElement"}, {"type":"TestDisplayElement","duration":5}]')
        self.assertEqual(len(elements), 1)
        self.assertIn('Unable to load test element 1', log)

    def test_non_array_root_uses_existing_fallback(self):
        with patch('load_hol_json.load_hol_json.print_exception') as error:
            elements, _ = self.load('{"type":"TestDisplayElement"}')
        self.assertEqual(len(elements), 1)
        error.assert_called_once()

    def test_empty_playlist_uses_fallback(self):
        elements, _ = self.load('[]')
        self.assertEqual(len(elements), 1)
