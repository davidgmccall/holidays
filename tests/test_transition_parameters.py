import io
import json
import unittest
from contextlib import redirect_stdout
from load_hol_json.load_hol_json import load_hol_json, _load_element_transition
from global_vars import Vars


class TransitionParameterTests(unittest.TestCase):
    def load(self, transition):
        entries = [{"type": "TestDisplayElement", "duration": 1,
                    "transIn": transition},
                   {"type": "TestDisplayElement", "duration": 1}]
        output = io.StringIO()
        with redirect_stdout(output):
            elements = load_hol_json(io.StringIO(json.dumps(entries)))
        return elements, output.getvalue()

    def transition(self, **overrides):
        values = {"name": "Fade In", "duration": 10, "steps": 4,
                  "direction": "in", "useOther": False}
        values.update(overrides)
        return values

    def test_invalid_duration_falls_back_without_dropping_elements(self):
        for duration in (-1, "10", None, True):
            with self.subTest(duration=duration):
                elements, output = self.load(self.transition(duration=duration))
                self.assertEqual(len(elements), 2)
                self.assertTrue(elements[0].transIn.isNone)
                self.assertIn("duration", output)

    def test_invalid_steps_fall_back(self):
        for steps in ("4", True):
            with self.subTest(steps=steps):
                elements, output = self.load(self.transition(steps=steps))
                self.assertEqual(len(elements), 2)
                self.assertTrue(elements[0].transIn.isNone)
                self.assertIn("steps", output)

    def test_negative_steps_are_accepted(self):
        elements, output = self.load(self.transition(steps=-4))
        self.assertEqual(len(elements), 2)
        self.assertFalse(_load_element_transition({"transIn": self.transition(steps=-4)}, "transIn", Vars.TRANSITION_IN, 1).isNone)
        self.assertEqual(output, "")

    def test_negative_scroller_axis_steps_are_accepted(self):
        elements, output = self.load(self.transition(name="Scroller", xstep=-1, ystep=-2))
        self.assertEqual(len(elements), 2)
        self.assertFalse(_load_element_transition({"transIn": self.transition(name="Scroller", xstep=-1, ystep=-2)}, "transIn", Vars.TRANSITION_IN, 1).isNone)
        self.assertEqual(output, "")

    def test_invalid_direction_falls_back(self):
        elements, output = self.load(self.transition(direction="sideways"))
        self.assertEqual(len(elements), 2)
        self.assertTrue(elements[0].transIn.isNone)
        self.assertIn("direction", output)

    def test_invalid_use_other_falls_back(self):
        elements, output = self.load(self.transition(useOther="yes"))
        self.assertEqual(len(elements), 2)
        self.assertIn("useOther", output)

    def test_valid_transition_remains_active_type(self):
        elements, output = self.load(self.transition())
        self.assertEqual(len(elements), 2)
        result = _load_element_transition({"transIn": self.transition()}, "transIn", Vars.TRANSITION_IN, 1)
        self.assertFalse(result.isNone)
        self.assertEqual(output, "")

    def test_invalid_spiral_direction_falls_back(self):
        elements, output = self.load(self.transition(name="Spiral", spiralDirection="left"))
        self.assertEqual(len(elements), 2)
        self.assertIn("spiralDirection", output)

    def test_invalid_scroller_axis_step_falls_back(self):
        elements, output = self.load(self.transition(name="Scroller", xstep="invalid", ystep=1))
        self.assertEqual(len(elements), 2)
        self.assertIn("xstep", output)
