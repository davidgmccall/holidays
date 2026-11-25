"""Regression checks for cycle-boundary helpers shared by display elements."""
import unittest
from unittest.mock import Mock
from PIL import Image
from element.image_display import ImageDisplayElement
from element.until_display import UntilDisplayElement
from global_vars import Vars


class CycleHelperTests(unittest.TestCase):
    def setUp(self):
        self.elements = (ImageDisplayElement(Image.new('RGB', (8, 8))), UntilDisplayElement())

    def test_forward_cycle_restart(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False)
                element.transOut = Mock(active=False, atEnd=True, isNone=False)
                element.displayed = True
                element.stepAnimationForward()
                element.transIn.reset.assert_called_once_with()
                element.transOut.reset.assert_called_once_with(active=False)
                self.assertFalse(element.displayed)

    def test_forward_outgoing_activation(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False)
                element.transOut = Mock(active=False, atEnd=False, isNone=False)
                element.displayed = False
                element.stepAnimationForward()
                element.transOut.reset.assert_called_once_with()
                self.assertFalse(element.displayed)

    def test_backward_cycle_with_no_incoming_transition(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False, isNone=True)
                element.transOut = Mock(active=False, isNone=False)
                element.displayed = False
                element.stepAnimationBackward()
                element.transIn.reset.assert_called_once_with(Vars.BACKWARDS)
                element.transOut.reset.assert_called_once_with(Vars.BACKWARDS)
                self.assertFalse(element.displayed)

    def test_backward_cycle_with_incoming_transition(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False, isNone=False)
                element.transOut = Mock(active=False)
                element.displayed = False
                element.stepAnimationBackward()
                element.transIn.reset.assert_called_once_with(Vars.BACKWARDS)
                element.transOut.reset.assert_not_called()
                self.assertFalse(element.displayed)


if __name__ == '__main__':
    unittest.main()
