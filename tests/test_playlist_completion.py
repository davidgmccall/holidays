"""Controller completion contract across managed and legacy element types."""
import unittest
from datetime import datetime
from PIL import Image
from playback_completion import should_advance_playlist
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


class PlaylistCompletionTests(unittest.TestCase):
    def elements(self):
        yield ImageDisplayElement(Image.new('RGB', (16, 16)),
                                  transIn=FadeIn(steps=2), transOut=FadeOut(steps=2))
        yield UntilDisplayElement(datetime(2026, 12, 25),
                                  transIn=FadeIn(steps=2), transOut=FadeOut(steps=2))

    def test_managed_elements_advance_only_after_completion(self):
        for element in self.elements():
            with self.subTest(element=type(element).__name__):
                for _ in range(20):
                    frame = element.display(FakeDisplay())
                    self.assertEqual(should_advance_playlist(element, frame),
                                     element.isPlaybackComplete)
                    if element.isPlaybackComplete:
                        break
                    element.stepAnimationForward()
                self.assertTrue(element.isPlaybackComplete)

    def test_legacy_element_none_still_advances(self):
        class LegacyElement:
            pass
        self.assertTrue(should_advance_playlist(LegacyElement(), None))
        self.assertFalse(should_advance_playlist(LegacyElement(), object()))

    def test_reset_prevents_premature_advancement(self):
        for element in self.elements():
            for _ in range(20):
                if element.isPlaybackComplete:
                    break
                element.stepAnimationForward()
            self.assertTrue(should_advance_playlist(element, element.display(FakeDisplay())))
            element.reset()
            self.assertFalse(should_advance_playlist(element, element.display(FakeDisplay())))

    def test_completion_contract_does_not_mutate_state(self):
        for element in self.elements():
            before = (element.displayed, element.transIn.active, element.transOut.active)
            should_advance_playlist(element, object())
            after = (element.displayed, element.transIn.active, element.transOut.active)
            self.assertEqual(before, after)
