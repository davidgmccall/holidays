"""Regression coverage for shared outgoing rendering and step priority."""
import unittest
from unittest.mock import Mock
from element.display import DisplayElement
from global_vars import Vars


class TransitionEdges(unittest.TestCase):
    def setUp(self):
        self.element = DisplayElement()
        self.canvas = Mock(width=560, height=1000)
        self.canvas.getPrevImage.return_value = 'prev'
        self.canvas.getNextImage.return_value = 'next'
        self.canvas.getBackgroundColor.return_value = (0, 0, 0)
        self.element.transIn = Mock(active=False)
        self.element.transOut = Mock(active=False)
        self.element.displayed = False

    def test_both_active_renders_incoming_before_outgoing(self):
        calls = []
        self.element.transIn.active = True
        self.element.transOut.active = True
        self.element.transIn.display.side_effect = lambda *args: calls.append('in') or 'in-frame'
        self.element.transOut.display.side_effect = lambda *args: calls.append('out') or 'out-frame'
        self.assertEqual(self.element.displayTransitionFrame(self.canvas, 'image'), 'out-frame')
        self.assertEqual(calls, ['in', 'out'])

    def test_outgoing_none_fallback_depends_on_displayed(self):
        self.element.transOut.active = True
        self.element.transOut.display.return_value = None
        self.assertEqual(self.element.displayTransitionFrame(self.canvas, 'image'), 'image')
        self.element.displayed = True
        self.assertIsNone(self.element.displayTransitionFrame(self.canvas, 'image'))

    def test_active_outgoing_takes_priority_over_at_end(self):
        self.element.transOut.active = True
        self.element.transOut.atEnd = True
        self.element.stepAnimationForward()
        self.element.transOut.stepAnimationForward.assert_not_called()
        self.element.transOut.reset.assert_called_once_with(Vars.NO_DIRECTION, active=False)
        self.element.transIn.reset.assert_not_called()

    def test_inactive_outgoing_at_end_restarts_cycle(self):
        self.element.transOut.active = False
        self.element.transOut.atEnd = True
        self.element.transOut.isNone = False
        self.element.stepAnimationForward()
        self.element.transIn.reset.assert_called_once_with()
        self.element.transOut.reset.assert_called_once_with(active=False)
        self.assertFalse(self.element.displayed)


if __name__ == '__main__':
    unittest.main()
