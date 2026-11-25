"""Regression checks for shared reset and initial playback state."""
import unittest
from datetime import datetime
from PIL import Image
from element.image_display import ImageDisplayElement
from element.until_display import UntilDisplayElement


class ResetPlaybackTests(unittest.TestCase):
    def test_initial_state_and_reset(self):
        elements = (
            ImageDisplayElement(Image.new("RGB", (24, 32))),
            UntilDisplayElement(data=datetime(2026, 12, 25)),
        )
        for element in elements:
            with self.subTest(element=type(element).__name__):
                self.assertEqual(element.initiallyDisplayed,
                                 element.transIn.isNone and element.transOut.isNone)
                element.displayed = not element.initiallyDisplayed
                element.resetPlayback()
                self.assertEqual(element.displayed, element.initiallyDisplayed)
                self.assertFalse(element.transOut.active)

    def test_reset_uses_shared_initial_state(self):
        elements = (
            ImageDisplayElement(Image.new("RGB", (24, 32))),
            UntilDisplayElement(data=datetime(2026, 12, 25)),
        )
        for element in elements:
            with self.subTest(element=type(element).__name__):
                element.displayed = not element.initiallyDisplayed
                element.reset()
                self.assertEqual(element.displayed, element.initiallyDisplayed)
                self.assertFalse(element.transOut.active)

    def test_reset_restarts_completed_image(self):
        element = ImageDisplayElement(Image.new("RGB", (24, 32)))
        element.displayed = True
        element.reset()
        self.assertEqual(element.displayed, element.initiallyDisplayed)


if __name__ == "__main__":
    unittest.main()
