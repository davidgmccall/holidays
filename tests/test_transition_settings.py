"""Regression coverage for the shared incoming/outgoing transition settings."""
import unittest
from unittest.mock import Mock
from transition_fixtures import transition_settings_fixture

class TransitionSettingsTests(unittest.TestCase):
    def setUp(self):
        Display, self.ins, self.outs = transition_settings_fixture()
        self.display = Display.__new__(Display)
        self.display.transInMenu = Mock()
        self.display.transOutMenu = Mock()
        self.display.callDisplayElementFunc = Mock()
        for t in self.ins + self.outs:
            t.reset_mock()
            for attribute in ("steps", "duration"):
                t.__dict__.pop(attribute, None)

    def test_both_directions_update_only_their_presets(self):
        self.display.setTransInSteps(-3)
        self.assertEqual(self.display.transInSteps, -3)
        self.assertTrue(all(t.steps == -3 for t in self.ins))
        self.assertTrue(all('steps' not in t.__dict__ for t in self.outs))
        self.display.setTransOutDuration(0)
        self.assertEqual(self.display.transOutDuration, 0)
        self.assertTrue(all(t.duration == 0 for t in self.outs))
        self.display.callDisplayElementFunc.assert_any_call("setTransInSteps", -3)
        self.display.callDisplayElementFunc.assert_any_call("setTransOutDuration", 0)

    def test_skips_element_updates_when_requested(self):
        self.display.setTransOutSteps(0, passToDisplayElement=False)
        self.display.setTransInDuration(4, passToDisplayElement=False)
        self.display.callDisplayElementFunc.assert_not_called()
        self.display.transOutMenu.entryconfigure.assert_called_once_with(2, label="Steps: 0")
        self.display.transInMenu.entryconfigure.assert_called_once_with(1, label="Speed: 4 ms")

    def test_invalid_values_do_not_mutate(self):
        for method, value in (("setTransInSteps", True), ("setTransOutSteps", 2.5), ("setTransInDuration", -1), ("setTransOutDuration", "4")):
            with self.subTest(method=method), self.assertRaises(ValueError):
                getattr(self.display, method)(value)
        self.display.callDisplayElementFunc.assert_not_called()
        self.display.transInMenu.entryconfigure.assert_not_called()
        self.display.transOutMenu.entryconfigure.assert_not_called()

if __name__ == "__main__": unittest.main()
