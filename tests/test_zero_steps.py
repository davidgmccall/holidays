import io
import json
import unittest
from load_hol_json.load_hol_json import _load_element_transition
from global_vars import Vars
from transition.fader import Fader


class ZeroTransitionStepsTests(unittest.TestCase):
    def test_zero_steps_loads_without_fallback(self):
        entries = [{"type": "TestDisplayElement", "duration": 1, "transIn": {
            "name": "Fade In", "duration": 10, "steps": 0,
            "direction": "in", "useOther": False}}]
        transition = _load_element_transition(entries[0], "transIn", Vars.TRANSITION_IN, 1)
        self.assertEqual(transition.steps, 0)
        self.assertFalse(transition.isNone)

    def test_zero_steps_complete_immediately_in_both_directions(self):
        transition = Fader(steps=0)
        for direction in (Vars.FORWARDS, Vars.BACKWARDS):
            transition.reset(direction, active=True)
            self.assertTrue(transition.atEnd)
            self.assertIsNone(transition.display(None, 1, 1))

    def test_zero_steps_do_not_break_step_counter(self):
        transition = Fader(steps=0)
        transition.stepAnimationForward()
        transition.stepAnimationBackward()
        self.assertEqual(transition.step, 0)
