"""End-to-end stepping regression checks using real transition objects."""
import unittest
import copy
from datetime import datetime
from PIL import Image
from element.display import PlaybackPhase
from element.image_display import ImageDisplayElement
from element.until_display import UntilDisplayElement
from transition.fade_in import FadeIn
from transition.fade_out import FadeOut


class SequenceTests(unittest.TestCase):
    def elements(self, incoming, outgoing):
        return (
            ImageDisplayElement(Image.new('RGB', (16, 16)), transIn=copy.deepcopy(incoming), transOut=copy.deepcopy(outgoing)),
            UntilDisplayElement(data=datetime(2026, 12, 25), transIn=copy.deepcopy(incoming), transOut=copy.deepcopy(outgoing)),
        )

    def test_forward_no_transitions_reaches_completion_and_resets(self):
        for element in self.elements(None, None):
            with self.subTest(type=type(element).__name__):
                element.reset()
                self.assertIs(element.playbackPhase, PlaybackPhase.COMPLETE)
                element.stepAnimationForward()
                self.assertIs(element.playbackPhase, PlaybackPhase.SHOWING)
                element.stepAnimationForward()
                self.assertIs(element.playbackPhase, PlaybackPhase.COMPLETE)
                element.reset()
                self.assertIs(element.playbackPhase, PlaybackPhase.COMPLETE)

    def test_forward_incoming_and_outgoing_sequence(self):
        for element in self.elements(FadeIn(steps=2), FadeOut(steps=2)):
            with self.subTest(type=type(element).__name__):
                self.assertIs(element.playbackPhase, PlaybackPhase.ENTERING)
                phases = []
                for _ in range(12):
                    element.stepAnimationForward()
                    phases.append(element.playbackPhase)
                self.assertIn(PlaybackPhase.SHOWING, phases)
                self.assertIn(PlaybackPhase.EXITING, phases)
                self.assertTrue(element.transOut.active)
                self.assertIn(PlaybackPhase.EXITING, phases)

    def test_backward_steps_stay_within_valid_phases(self):
        for element in self.elements(FadeIn(steps=2), FadeOut(steps=2)):
            with self.subTest(type=type(element).__name__):
                for _ in range(8):
                    element.stepAnimationForward()
                for _ in range(12):
                    element.stepAnimationBackward()
                    self.assertIsInstance(element.playbackPhase, PlaybackPhase)
                element.reset()
                self.assertIs(element.playbackPhase, PlaybackPhase.ENTERING)

    def test_reset_after_forward_sequence_restores_initial_state(self):
        for element in self.elements(FadeIn(steps=2), FadeOut(steps=2)):
            with self.subTest(type=type(element).__name__):
                for _ in range(8):
                    element.stepAnimationForward()
                element.reset()
                self.assertFalse(element.displayed)
                self.assertTrue(element.transIn.active)
                self.assertFalse(element.transOut.active)
                self.assertIs(element.playbackPhase, PlaybackPhase.ENTERING)
