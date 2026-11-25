"""Validate GUI transition durations without requiring a Tk window."""
import ast
from pathlib import Path
import unittest
from unittest.mock import Mock

source = ast.parse((Path(__file__).resolve().parents[1] / "display.py").read_text())
cls = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == "Display")
names = {"_validateTransitionDuration", "_setTransitionParameter", "setTransInDuration", "setTransOutDuration"}
methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
namespace = {"transIns": [Mock(duration=5)], "transOuts": [Mock(duration=7)]}
exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ClassDef(name="Display", bases=[], keywords=[], body=methods, decorator_list=[])], type_ignores=[])), "display.py", "exec"), namespace)
Display = namespace["Display"]

class DurationValidationTests(unittest.TestCase):
    def setUp(self):
        self.display = Display.__new__(Display)
        self.display.transInDuration = 5
        self.display.transOutDuration = 7
        self.display.transInMenu = Mock()
        self.display.transOutMenu = Mock()
        self.display.callDisplayElementFunc = Mock()
        namespace["transIns"][0].duration = 5
        namespace["transOuts"][0].duration = 7

    def test_invalid_in_duration_does_not_change_state(self):
        for value in (-1, 2.5, True, "3", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.display.setTransInDuration(value)
        self.assertEqual(self.display.transInDuration, 5)
        self.assertEqual(namespace["transIns"][0].duration, 5)
        self.display.transInMenu.entryconfigure.assert_not_called()
        self.display.callDisplayElementFunc.assert_not_called()

    def test_invalid_out_duration_does_not_change_state(self):
        for value in (-1, 2.5, False, "3", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.display.setTransOutDuration(value)
        self.assertEqual(self.display.transOutDuration, 7)
        self.assertEqual(namespace["transOuts"][0].duration, 7)
        self.display.transOutMenu.entryconfigure.assert_not_called()
        self.display.callDisplayElementFunc.assert_not_called()

    def test_valid_durations_update_state_and_elements(self):
        self.display.setTransInDuration(12)
        self.display.setTransOutDuration(15)
        self.assertEqual((self.display.transInDuration, self.display.transOutDuration), (12, 15))
        self.assertEqual((namespace["transIns"][0].duration, namespace["transOuts"][0].duration), (12, 15))
        self.assertEqual(self.display.callDisplayElementFunc.call_count, 2)

    def test_zero_is_accepted_for_saved_file_compatibility(self):
        self.display.setTransInDuration(0, passToDisplayElement=False)
        self.display.setTransOutDuration(0, passToDisplayElement=False)
        self.assertEqual((self.display.transInDuration, self.display.transOutDuration), (0, 0))
        self.display.callDisplayElementFunc.assert_not_called()

if __name__ == "__main__":
    unittest.main()
