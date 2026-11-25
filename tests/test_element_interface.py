"""Regression tests for controller-dispatched optional element setters."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ElementInterfaceTests(unittest.TestCase):
    def test_optional_setters_remain_in_base(self):
        from element.display import DisplayElement
        for name in ("setForegroundColor", "setBackgroundColor", "setText", "setAdjYText", "setAdjHeightText"):
            self.assertTrue(callable(getattr(DisplayElement, name)))

    def test_optional_setters_are_noops_on_base(self):
        from element.display import DisplayElement
        element = DisplayElement()
        for name in ("setForegroundColor", "setBackgroundColor", "setText", "setAdjYText", "setAdjHeightText"):
            self.assertIsNone(getattr(element, name)(0))

    def test_controller_dispatch_and_text_override_preserved(self):
        from element.display import DisplayElement
        from element.text_display import TextDisplayElement
        from display import Display
        from unittest.mock import Mock
        controller = Display.__new__(Display)
        controller.callDisplayElementFunc = Mock()
        controller.adjYTextParentMenu = None
        controller.adjHeightTextParentMenu = None
        for name in ("setAdjYText", "setAdjHeightText"):
            controller.callDisplayElementFunc.reset_mock()
            getattr(controller, name)(3)
            controller.callDisplayElementFunc.assert_called_once_with(name, 3)
        self.assertIsNot(TextDisplayElement.setAdjHeightText, DisplayElement.setAdjHeightText)

    def test_legacy_serialization_hooks_remain(self):
        from element.display import DisplayElement
        self.assertIn("__getstate__", DisplayElement.__dict__)
        self.assertIn("__setstate__", DisplayElement.__dict__)
