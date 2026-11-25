"""Regression tests for outgoing transitions that used to wrap indefinitely."""
import unittest
from datetime import datetime
from PIL import Image
from element.display import PlaybackPhase
from element.image_display import ImageDisplayElement
from element.until_display import UntilDisplayElement
from transition.fade_in import FadeIn
from transition.fade_out import FadeOut


class FakeDisplay:
    width = 16
    height = 16

    def getBackgroundColor(self):
        return '#000000'

    def getNextImage(self):
        return None

    def getPrevImage(self):
        return None


class OutgoingCompletionTests(unittest.TestCase):
    def elements(self, incoming=None):
        for element_class, data in (
            (ImageDisplayElement, Image.new('RGB', (16, 16))),
            (UntilDisplayElement, datetime(2026, 12, 25)),
        ):
            yield element_class(data, transIn=incoming, transOut=FadeOut(steps=2))

    def test_outgoing_finishes_without_wrapping(self):
        for element in self.elements():
            with self.subTest(element=type(element).__name__):
                for _ in range(12):
                    if element.playbackPhase is PlaybackPhase.COMPLETE:
                        break
                    element.stepAnimationForward()
                self.assertIs(element.playbackPhase, PlaybackPhase.COMPLETE)
                self.assertFalse(element.transOut.active)
                self.assertTrue(element.transOut.atEnd)
                self.assertIsNone(element.display(FakeDisplay()))

    def test_incoming_then_outgoing_finishes(self):
        for element in self.elements(FadeIn(steps=2)):
            with self.subTest(element=type(element).__name__):
                phases = []
                for _ in range(15):
                    phases.append(element.playbackPhase)
                    if element.playbackPhase is PlaybackPhase.COMPLETE:
                        break
                    element.stepAnimationForward()
                self.assertIn(PlaybackPhase.ENTERING, phases)
                self.assertIn(PlaybackPhase.EXITING, phases)
                self.assertIs(element.playbackPhase, PlaybackPhase.COMPLETE)
                self.assertIsNone(element.display(FakeDisplay()))

    def test_next_step_restarts_forward_cycle(self):
        for element in self.elements(FadeIn(steps=2)):
            with self.subTest(element=type(element).__name__):
                for _ in range(15):
                    if element.playbackPhase is PlaybackPhase.COMPLETE:
                        break
                    element.stepAnimationForward()
                element.stepAnimationForward()
                self.assertIs(element.playbackPhase, PlaybackPhase.ENTERING)
                self.assertTrue(element.transIn.active)

    def test_reset_after_completion(self):
        for element in self.elements(FadeIn(steps=2)):
            with self.subTest(element=type(element).__name__):
                for _ in range(15):
                    if element.playbackPhase is PlaybackPhase.COMPLETE:
                        break
                    element.stepAnimationForward()
                element.reset()
                self.assertIs(element.playbackPhase, PlaybackPhase.ENTERING)
                self.assertFalse(element.displayed)
