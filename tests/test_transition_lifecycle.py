"""Regression checks for playlist completion and transition image selection."""
import unittest
from datetime import datetime
from unittest.mock import Mock, patch
from PIL import Image
from element.until_display import UntilDisplayElement
from element.image_display import ImageDisplayElement
from global_vars import Vars


class TransitionLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.canvas = Mock(width=120, height=160)
        self.canvas.getPrevImage.return_value = 'previous'
        self.canvas.getNextImage.return_value = 'next'
        self.canvas.getBackgroundColor.return_value = (0, 0, 0)
        self.until = UntilDisplayElement(data=datetime(2024, 12, 25), holidayName='Christmas')
        self.image = ImageDisplayElement(Image.new('RGB', (120, 160)))

    def test_no_transition_advances_after_step(self):
        for element in (self.until, self.image):
            with self.subTest(element=type(element).__name__):
                element.displayed = False
                self.assertIsNotNone(element.display(self.canvas))
                element.stepAnimationForward()
                self.assertIsNone(element.display(self.canvas))
                element.reset()
                element.displayed = False
                self.assertIsNotNone(element.display(self.canvas))

    def test_outgoing_transition_uses_next_image(self):
        for element in (self.until, self.image):
            with self.subTest(element=type(element).__name__):
                transition = Mock(active=True, isNone=False, atEnd=False, atBegin=True)
                transition.display.return_value = 'transition frame'
                element.transOut = transition
                element.transIn = Mock(active=False, isNone=True)
                element.displayed = True
                self.assertEqual(element.display(self.canvas), 'transition frame')
                self.assertEqual(transition.display.call_args.args[3], 'next')

    def test_incoming_transition_uses_previous_image(self):
        for element in (self.until, self.image):
            with self.subTest(element=type(element).__name__):
                transition = Mock(active=True, isNone=False, atEnd=False, atBegin=True)
                transition.display.return_value = 'incoming frame'
                element.transIn = transition
                element.transOut = Mock(active=False, isNone=True)
                element.displayed = False
                self.assertEqual(element.display(self.canvas), 'incoming frame')
                self.assertEqual(transition.display.call_args.args[3], 'previous')

    def test_until_render_dimensions(self):
        self.until.displayed = False
        with patch.object(self.until, 'getDaysUntil', return_value=10):
            frame = self.until.display(self.canvas)
        self.assertEqual(frame.size, (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT))


if __name__ == '__main__':
    unittest.main()


class SharedSteppingTests(unittest.TestCase):
    """Exercise the shared stepping lifecycle on both element types."""

    def setUp(self):
        self.elements = (
            UntilDisplayElement(data=datetime(2024, 12, 25)),
            ImageDisplayElement(Image.new('RGB', (120, 160))),
        )

    def test_forward_incoming_active(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=True, atEnd=False)
                element.transOut = Mock(active=False)
                element.displayed = True
                element.stepAnimationForward()
                self.assertFalse(element.displayed)
                element.transIn.stepAnimationForward.assert_called_once_with()

    def test_forward_incoming_finished(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=True, atEnd=True)
                element.transOut = Mock(active=False)
                element.stepAnimationForward()
                element.transIn.reset.assert_called_once_with(active=False)
                element.transOut.reset.assert_called_once_with(active=False)

    def test_forward_outgoing_active(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False)
                element.transOut = Mock(active=True, atEnd=False)
                element.stepAnimationForward()
                self.assertTrue(element.displayed)
                element.transOut.stepAnimationForward.assert_called_once_with()

    def test_forward_outgoing_finished(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False)
                element.transOut = Mock(active=False, atEnd=True, isNone=False)
                element.stepAnimationForward()
                self.assertFalse(element.displayed)
                element.transIn.reset.assert_called_once_with()
                element.transOut.reset.assert_called_once_with(active=False)

    def test_backward_incoming_active(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=True, atBegin=False)
                element.transOut = Mock(active=False)
                element.stepAnimationBackward()
                self.assertFalse(element.displayed)
                element.transIn.stepAnimationBackward.assert_called_once_with()

    def test_backward_outgoing_active(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False)
                element.transOut = Mock(active=True, atBegin=False)
                element.stepAnimationBackward()
                element.transOut.stepAnimationBackward.assert_called_once_with()

    def test_backward_outgoing_at_begin(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False)
                element.transOut = Mock(active=True, atBegin=True)
                element.stepAnimationBackward()
                self.assertFalse(element.displayed)
                element.transIn.reset.assert_called_once_with(Vars.BACKWARDS, active=False)
                element.transOut.reset.assert_called_once_with(Vars.BACKWARDS, active=False)

    def test_reset_restores_initial_state(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.displayed = True
                element.reset()
                self.assertEqual(element.displayed, element.transIn.isNone and element.transOut.isNone)
