import unittest
from unittest.mock import Mock
from element.video_display import VideoDisplayElement
from video_fixtures import runtime_video


class VideoFrameCacheTests(unittest.TestCase):
    def setUp(self):
        self.element = runtime_video()

    def populate(self):
        for field in ("__firstFrame", "__curFrame", "__curFrameBBox", "__lastFrame"):
            setattr(self.element, "_VideoDisplayElement" + field, object())

    def assert_cleared(self):
        for field in ("__firstFrame", "__curFrame", "__curFrameBBox", "__lastFrame"):
            self.assertIsNone(getattr(self.element, "_VideoDisplayElement" + field))

    def test_crop_setters_invalidate_all_frames(self):
        for name in ("setCropTop", "setCropBottom", "setCropLeft", "setCropRight"):
            with self.subTest(name=name):
                self.populate()
                getattr(self.element, name)(2)
                self.assert_cleared()

    def test_range_setters_invalidate_all_frames(self):
        for name in ("setStartIndex", "setStopIndex"):
            with self.subTest(name=name):
                self.populate()
                getattr(self.element, name)(3)
                self.assert_cleared()

    def test_color_setters_invalidate_bbox_as_well(self):
        for name in ("setTopColor", "setBottomColor"):
            with self.subTest(name=name):
                self.populate()
                getattr(self.element, name)((12, 34, 56))
                self.assert_cleared()

    def test_video_replacement_releases_decoder_and_clears_frames(self):
        decoder = Mock()
        self.element._VideoDisplayElement__video = decoder
        self.element._VideoDisplayElement__currentRepeat = 5
        self.populate()
        self.element.setVideo(b"replacement")
        decoder.release.assert_called_once_with()
        self.assertIsNone(self.element._VideoDisplayElement__video)
        self.assert_cleared()
        self.assertEqual(self.element.data, b"replacement")
        self.assertEqual(self.element.currentRepeat, 0)
        self.assertFalse(self.element.displayed)

    def test_video_replacement_without_decoder(self):
        self.element.setVideo(b"replacement")
        self.assert_cleared()
