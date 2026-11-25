"""Regression tests for the extracted transition stepping branches."""
import unittest
from unittest.mock import Mock
from PIL import Image
from element.image_display import ImageDisplayElement
from element.until_display import UntilDisplayElement
from global_vars import Vars


class StepHelperTests(unittest.TestCase):
    def setUp(self):
        self.elements = (ImageDisplayElement(Image.new('RGB', (8, 8))), UntilDisplayElement())

    def test_forward_incoming_at_end(self):
        for element in self.elements:
            with self.subTest(type=type(element).__name__):
                element.transIn = Mock(active=True, atEnd=True)
                element.transOut = Mock(active=False)
                element.stepAnimationForward()
                self.assertFalse(element.displayed)
                element.transIn.reset.assert_called_once_with(active=False)
                element.transOut.reset.assert_called_once_with(active=False)

    def test_forward_outgoing_step(self):
        for element in self.elements:
            with self.subTest(type=type(element).__name__):
                element.transIn = Mock(active=False)
                element.transOut = Mock(active=True, atEnd=False)
                element.stepAnimationForward()
                self.assertTrue(element.displayed)
                element.transOut.stepAnimationForward.assert_called_once_with()

    def test_backward_incoming_at_begin(self):
        for element in self.elements:
            with self.subTest(type=type(element).__name__):
                element.transIn = Mock(active=True, atBegin=True)
                element.transOut = Mock(active=False, isNone=False)
                element.stepAnimationBackward()
                self.assertTrue(element.displayed)
                element.transIn.reset.assert_called_once_with(Vars.BACKWARDS, active=False)
                element.transOut.reset.assert_called_once_with(Vars.BACKWARDS)

    def test_backward_outgoing_at_begin(self):
        for element in self.elements:
            with self.subTest(type=type(element).__name__):
                element.transIn = Mock(active=False)
                element.transOut = Mock(active=True, atBegin=True)
                element.stepAnimationBackward()
                self.assertFalse(element.displayed)
                element.transIn.reset.assert_called_once_with(Vars.BACKWARDS, active=False)
                element.transOut.reset.assert_called_once_with(Vars.BACKWARDS, active=False)
