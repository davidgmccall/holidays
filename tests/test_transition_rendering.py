"""Regression checks for shared transition rendering behavior."""
import unittest
from unittest.mock import Mock
from element.display import DisplayElement


class TransitionRenderingTests(unittest.TestCase):
    def setUp(self):
        self.element = DisplayElement()
        self.display = Mock(width=560, height=1000)
        self.display.getPrevImage.return_value = 'previous'
        self.display.getNextImage.return_value = 'next'
        self.display.getBackgroundColor.return_value = (1, 2, 3)
        self.element.transIn = Mock(active=False)
        self.element.transOut = Mock(active=False)
        self.element.displayed = False

    def test_entering_passes_previous_image_and_geometry(self):
        self.element.transIn.active = True
        self.element.transIn.display.return_value = 'enter-frame'
        self.assertEqual(self.element.displayTransitionFrame(self.display, 'image'), 'enter-frame')
        self.element.transIn.display.assert_called_once_with(
            'image', 560, 1000, 'previous', (1, 2, 3))

    def test_exiting_passes_next_image_and_geometry(self):
        self.element.transOut.active = True
        self.element.transOut.display.return_value = 'exit-frame'
        self.assertEqual(self.element.displayTransitionFrame(self.display, 'image'), 'exit-frame')
        self.element.transOut.display.assert_called_once_with(
            'image', 560, 1000, 'next', (1, 2, 3))

    def test_showing_does_not_render_transitions(self):
        self.assertEqual(self.element.displayTransitionFrame(self.display, 'image'), 'image')
        self.element.transIn.display.assert_not_called()
        self.element.transOut.display.assert_not_called()

    def test_complete_does_not_render_transitions(self):
        self.element.displayed = True
        self.assertIsNone(self.element.displayTransitionFrame(self.display, 'image'))
        self.element.transIn.display.assert_not_called()
        self.element.transOut.display.assert_not_called()


if __name__ == '__main__':
    unittest.main()
