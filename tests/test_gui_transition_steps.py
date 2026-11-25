import unittest
from unittest.mock import Mock, patch

import ast
from pathlib import Path

source = ast.parse((Path(__file__).resolve().parents[1] / "display.py").read_text())
cls = next(node for node in source.body if isinstance(node, ast.ClassDef) and node.name == "Display")
methods = [node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name in ("_setTransitionParameter", "setTransInSteps", "setTransOutSteps")]
namespace = {"transIns": [], "transOuts": []}
exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ClassDef(name="Display", bases=[], keywords=[], body=methods, decorator_list=[])], type_ignores=[])), "display.py", "exec"), namespace)
Display = namespace["Display"]


class TransitionStepGuiTests(unittest.TestCase):
    def _display(self):
        obj = Display.__new__(Display)
        obj.transInMenu = None
        obj.transOutMenu = None
        obj.callDisplayElementFunc = Mock()
        return obj

    def test_negative_in_steps_are_allowed(self):
        obj = self._display()
        obj.setTransInSteps(-5)
        self.assertEqual(obj.transInSteps, -5)
        obj.callDisplayElementFunc.assert_called_once_with("setTransInSteps", -5)

    def test_negative_out_steps_are_allowed(self):
        obj = self._display()
        obj.setTransOutSteps(-7)
        self.assertEqual(obj.transOutSteps, -7)
        obj.callDisplayElementFunc.assert_called_once_with("setTransOutSteps", -7)

    def test_zero_allowed_in_both_directions(self):
        obj = self._display()
        obj.setTransInSteps(0)
        obj.setTransOutSteps(0)
        self.assertEqual((obj.transInSteps, obj.transOutSteps), (0, 0))
        self.assertEqual(obj.callDisplayElementFunc.call_count, 2)

    def test_non_integer_steps_rejected(self):
        obj = self._display()
        for value in (1.5, True, "-5"):
            with self.assertRaises(ValueError):
                obj.setTransInSteps(value)
            with self.assertRaises(ValueError):
                obj.setTransOutSteps(value)
        obj.callDisplayElementFunc.assert_not_called()


if __name__ == "__main__":
    unittest.main()
