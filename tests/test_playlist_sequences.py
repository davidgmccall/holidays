"""Phase 16: playlist completion sequences, without changing controller behavior."""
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


class LegacyElement:
    def __init__(self, frames):
        self.frames = list(frames)

    def display(self, display):
        return self.frames.pop(0) if self.frames else None


class PlaylistSequenceTests(unittest.TestCase):
    def managed_elements(self):
        return (
            ImageDisplayElement(Image.new('RGB', (16, 16)),
                                transIn=FadeIn(steps=2), transOut=FadeOut(steps=2)),
            UntilDisplayElement(datetime(2026, 12, 25),
                                transIn=FadeIn(steps=2), transOut=FadeOut(steps=2)),
        )

    def test_consecutive_legacy_completions_keep_return_value_contract(self):
        elements = [LegacyElement([None]), LegacyElement([None]),
                    LegacyElement([Image.new('RGB', (16, 16))])]
        results = [should_advance_playlist(element, element.display(FakeDisplay()))
                   for element in elements]
        self.assertEqual(results, [True, True, False])

    def test_managed_completion_followed_by_legacy_completion(self):
        managed = self.managed_elements()[0]
        for _ in range(30):
            if managed.isPlaybackComplete:
                break
            managed.stepAnimationForward()
        self.assertTrue(managed.isPlaybackComplete)
        legacy = LegacyElement([None])
        self.assertTrue(should_advance_playlist(managed, managed.display(FakeDisplay())))
        self.assertTrue(should_advance_playlist(legacy, legacy.display(FakeDisplay())))

    def test_mixed_element_types_do_not_require_playback_phase(self):
        managed = self.managed_elements()[1]
        legacy = LegacyElement([Image.new('RGB', (16, 16)), None])
        self.assertFalse(should_advance_playlist(managed, managed.display(FakeDisplay())))
        self.assertFalse(should_advance_playlist(legacy, legacy.display(FakeDisplay())))
        self.assertTrue(should_advance_playlist(legacy, legacy.display(FakeDisplay())))

    def test_restarted_managed_elements_produce_frames_again(self):
        for element in self.managed_elements():
            with self.subTest(element=type(element).__name__):
                for _ in range(30):
                    if element.isPlaybackComplete:
                        break
                    element.stepAnimationForward()
                self.assertTrue(element.isPlaybackComplete)
                element.reset()
                self.assertFalse(should_advance_playlist(element, element.display(FakeDisplay())))


if __name__ == '__main__':
    unittest.main()
