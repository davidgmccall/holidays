import unittest
from PIL import Image
from element.image_display import ImageDisplayElement
from element.video_display import VideoDisplayElement


class MediaRuntimeStateTests(unittest.TestCase):
    def test_image_reload_discards_stale_button_references(self):
        element = ImageDisplayElement(data=Image.new("RGB", (8, 8)))
        state = element.__getstate__()
        element.button = object()
        element.buttonImage = object()
        element.__setstate__(state)
        self.assertIsNone(element.button)
        self.assertIsNone(element.buttonImage)
        self.assertFalse(element.displayed)

    def test_image_new_and_reloaded_preview_state_matches(self):
        element = ImageDisplayElement(data=Image.new("RGB", (8, 8)))
        restored = ImageDisplayElement.__new__(ImageDisplayElement)
        restored.__setstate__(element.__getstate__())
        for field in ("button", "buttonImage"):
            self.assertEqual(getattr(element, field), getattr(restored, field))

    def test_video_reload_clears_transient_caches_and_buttons(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        element._initializeRuntimeState()
        for field in ("_VideoDisplayElement__video", "_VideoDisplayElement__firstFrame", "_VideoDisplayElement__curFrame", "_VideoDisplayElement__curFrameBBox", "_VideoDisplayElement__lastFrame", "button", "buttonImage", "buttonVideo"):
            setattr(element, field, object())
        element._VideoDisplayElement__currentRepeat = 4
        element._initializeRuntimeState()
        self.assertEqual(element.currentRepeat, 0)
        for field in ("_VideoDisplayElement__video", "_VideoDisplayElement__firstFrame", "_VideoDisplayElement__curFrame", "_VideoDisplayElement__curFrameBBox", "_VideoDisplayElement__lastFrame", "button", "buttonImage", "buttonVideo"):
            self.assertIsNone(getattr(element, field), field)

    def test_video_reload_initializes_runtime_without_decoding(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        state = (b"video", 20, (0, 0, 0), (0, 0, 0), 1, Image.Resampling.LANCZOS, 0, 1, 0, 0, 0, 0, None, None)
        element.__setstate__(state)
        self.assertEqual(element.data, b"video")
        self.assertIsNone(element.buttonVideo)
        self.assertIsNone(element._VideoDisplayElement__video)
        self.assertIsNone(element._VideoDisplayElement__curFrameBBox)
