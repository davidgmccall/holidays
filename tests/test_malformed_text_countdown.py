import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from unittest.mock import patch
from element import TestDisplayElement
from load_hol_json.load_hol_json import load_hol_json


def entry(kind):
    base = dict(type=kind, duration=1, foregroundColor="#ffffff", backgroundColor="#000000", adjYText=0, fontIndex=0, antiAliasing=True)
    if kind == "TextDisplayElement":
        base.update(text="Hello", adjHeightText=1)
    else:
        base.update(date="12/25", holidayName="Christmas")
    return base


class MalformedTextCountdownEntries(unittest.TestCase):
    def assert_skips(self, bad, expected):
        output = io.StringIO()
        with redirect_stdout(output):
            elements = load_hol_json(io.StringIO(json.dumps([bad, dict(type="TestDisplayElement", duration=1)])))
        self.assertEqual(len(elements), 1)
        self.assertIsInstance(elements[0], TestDisplayElement)
        self.assertIn(expected, output.getvalue())

    def test_text_missing_field(self):
        bad = entry("TextDisplayElement"); del bad["text"]
        self.assert_skips(bad, "text element 1")

    def test_text_invalid_font(self):
        bad = entry("TextDisplayElement"); bad["fontIndex"] = -1
        self.assert_skips(bad, "invalid fontIndex")

    def test_countdown_invalid_date(self):
        bad = entry("UntilDisplayElement"); bad["date"] = "02/30"
        self.assert_skips(bad, "countdown element 1")

    def test_countdown_missing_field(self):
        bad = entry("UntilDisplayElement"); del bad["duration"]
        self.assert_skips(bad, "countdown element 1")

    def test_countdown_invalid_font_type(self):
        bad = entry("UntilDisplayElement"); bad["fontIndex"] = "0"
        self.assert_skips(bad, "invalid fontIndex")

    def test_valid_text(self):
        marker = object()
        with patch("load_hol_json.load_hol_json.TextDisplayElement", return_value=marker):
            result = load_hol_json(io.StringIO(json.dumps([entry("TextDisplayElement")])))
        self.assertEqual(result, [marker])

    def test_valid_countdown_and_override(self):
        marker = object()
        actual = datetime(2026, 11, 22)
        with patch("load_hol_json.load_hol_json.UntilDisplayElement", return_value=marker) as constructor:
            result = load_hol_json(io.StringIO(json.dumps([entry("UntilDisplayElement")])), holActual=actual)
        self.assertEqual(result, [marker])
        self.assertEqual(constructor.call_args.kwargs["data"], actual.date())
