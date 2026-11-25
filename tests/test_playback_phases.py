"""State derivation and rendering regression checks for Phase 4."""
import unittest
from datetime import datetime
from unittest.mock import Mock
from PIL import Image
from element.display import PlaybackPhase
from element.image_display import ImageDisplayElement
from element.until_display import UntilDisplayElement


class PlaybackPhaseTests(unittest.TestCase):
    def setUp(self):
        self.elements = [
            ImageDisplayElement(Image.new('RGB', (24, 32))),
            UntilDisplayElement(data=datetime(2026, 12, 25)),
        ]
        self.canvas = Mock(width=24, height=32)
        self.canvas.getPrevImage.return_value = 'prev'
        self.canvas.getNextImage.return_value = 'next'
        self.canvas.getBackgroundColor.return_value = (0, 0, 0)

    def test_derived_phases(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=True)
                element.transOut = Mock(active=False)
                element.displayed = False
                self.assertIs(element.playbackPhase, PlaybackPhase.ENTERING)
                element.transIn.active = False
                self.assertIs(element.playbackPhase, PlaybackPhase.SHOWING)
                element.transOut.active = True
                self.assertIs(element.playbackPhase, PlaybackPhase.EXITING)
                element.displayed = True
                self.assertIs(element.playbackPhase, PlaybackPhase.EXITING)
                element.transOut.active = False
                self.assertIs(element.playbackPhase, PlaybackPhase.COMPLETE)

    def test_transition_none_fallback_and_completion(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.displayed = False
                element.transIn = Mock(active=True)
                element.transIn.display.return_value = None
                element.transOut = Mock(active=False)
                frame = element.displayTransitionFrame(self.canvas, 'image')
                self.assertEqual(frame, 'image')
                element.transIn.active = False
                element.transOut.active = True
                element.transOut.display.return_value = None
                self.assertEqual(element.displayTransitionFrame(self.canvas, 'image'), 'image')
                element.displayed = True
                self.assertIsNone(element.displayTransitionFrame(self.canvas, 'image'))
                element.transOut.active = False
                self.assertIsNone(element.displayTransitionFrame(self.canvas, 'image'))

    def test_both_active_outgoing_wins_as_before(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.displayed = False
                element.transIn = Mock(active=True)
                element.transIn.display.return_value = 'incoming'
                element.transOut = Mock(active=True)
                element.transOut.display.return_value = 'outgoing'
                self.assertEqual(element.displayTransitionFrame(self.canvas, 'image'), 'outgoing')
                element.transIn.display.assert_called_once()
                element.transOut.display.assert_called_once()


if __name__ == '__main__':
    unittest.main()
