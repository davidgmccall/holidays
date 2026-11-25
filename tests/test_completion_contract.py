"""Phase 14: completion is derived, not independently mutable."""
import unittest
from datetime import datetime
from PIL import Image
from element.display import PlaybackPhase
from element.image_display import ImageDisplayElement
from element.until_display import UntilDisplayElement
from transition.fade_in import FadeIn
from transition.fade_out import FadeOut


class CompletionContractTests(unittest.TestCase):
    def elements(self):
        yield ImageDisplayElement(Image.new('RGB', (16, 16)),
                                  transIn=FadeIn(steps=2), transOut=FadeOut(steps=2))
        yield UntilDisplayElement(datetime(2026, 12, 25),
                                  transIn=FadeIn(steps=2), transOut=FadeOut(steps=2))

    def test_completion_agrees_with_playback_phase_at_every_step(self):
        for element in self.elements():
            with self.subTest(element=type(element).__name__):
                for _ in range(16):
                    self.assertEqual(element.isPlaybackComplete,
                                     element.playbackPhase is PlaybackPhase.COMPLETE)
                    if element.isPlaybackComplete:
                        break
                    element.stepAnimationForward()
                self.assertTrue(element.isPlaybackComplete)

    def test_reset_clears_completion(self):
        for element in self.elements():
            with self.subTest(element=type(element).__name__):
                for _ in range(16):
                    if element.isPlaybackComplete:
                        break
                    element.stepAnimationForward()
                self.assertTrue(element.isPlaybackComplete)
                element.reset()
                self.assertFalse(element.isPlaybackComplete)
                self.assertIs(element.playbackPhase, PlaybackPhase.ENTERING)

    def test_completion_is_read_only(self):
        for element in self.elements():
            with self.subTest(element=type(element).__name__):
                with self.assertRaises(AttributeError):
                    element.isPlaybackComplete = True
