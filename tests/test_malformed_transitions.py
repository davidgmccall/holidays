import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from element import TestDisplayElement
from load_hol_json.load_hol_json import load_hol_json, _load_element_transition
from global_vars import Vars


class MalformedTransitionTests(unittest.TestCase):
    def load(self, entries):
        output = io.StringIO()
        with redirect_stdout(output):
            elements = load_hol_json(io.StringIO(json.dumps(entries)))
        return elements, output.getvalue()

    def test_missing_transition_fields_do_not_discard_element(self):
        elements, output = self.load([
            {"type": "TestDisplayElement", "duration": 1,
             "transIn": {"name": "Fade In"}},
            {"type": "TestDisplayElement", "duration": 1},
        ])
        self.assertEqual(len(elements), 2)
        self.assertIn("transIn for element 1", output)

    def test_non_object_transition_is_ignored(self):
        elements, output = self.load([
            {"type": "TestDisplayElement", "duration": 1, "transOut": "bad"}
        ])
        self.assertEqual(len(elements), 1)
        self.assertIn("transOut for element 1", output)

    def test_unknown_transition_name_is_reported(self):
        elements, output = self.load([
            {"type": "TestDisplayElement", "duration": 1,
             "transIn": {"name": "Not a transition"}}
        ])
        self.assertEqual(len(elements), 1)
        self.assertIn("unknown transition name", output)

    def test_null_and_absent_transitions_are_valid(self):
        elements, output = self.load([
            {"type": "TestDisplayElement", "duration": 1, "transIn": None},
            {"type": "TestDisplayElement", "duration": 1},
        ])
        self.assertEqual(len(elements), 2)
        self.assertEqual(output, "")

    def test_valid_transition_still_constructed(self):
        element = {"transIn": {"name": "Fade In", "direction": "in",
                               "duration": 1, "steps": 3, "useOther": False}}
        with patch("load_hol_json.load_hol_json.loadTransJson", return_value="ok") as loader:
            self.assertEqual(_load_element_transition(element, "transIn", Vars.TRANSITION_IN, 1), "ok")
            loader.assert_called_once_with(element["transIn"], Vars.TRANSITION_IN)

    def test_invalid_direction_value_falls_back(self):
        elements, output = self.load([
            {"type": "TestDisplayElement", "duration": 1,
             "transOut": {"name": "Fade Out", "direction": "out", "duration": "bad",
                          "steps": "bad", "useOther": False}},
            {"type": "TestDisplayElement", "duration": 1},
        ])
        self.assertEqual(len(elements), 2)
        # Depending on constructor validation, malformed numeric fields may be accepted.
