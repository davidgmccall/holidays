import unittest
from unittest.mock import patch
from PIL import Image
from element.video_display import VideoDisplayElement


class VideoPreviewTests(unittest.TestCase):
    def test_shared_preview_retains_legacy_reference(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        element.button = type("FakeButton", (), {"config": lambda self, **kwargs: setattr(self, "image", kwargs["image"])})()
        element.topColor = (0, 0, 0)
        element.bottomColor = (255, 255, 255)
        element._VideoDisplayElement__curFrameBBox = (0, 0, 40, 20)
        element._VideoDisplayElement__firstFrame = Image.new("RGB", (40, 20))
        with patch("PIL.ImageTk.PhotoImage", return_value=object()) as photo:
            element.setButtonVideo(100, 10)
        photo.assert_called_once()
        self.assertIs(element.buttonVideo, element.buttonImage)
        self.assertIs(element.button.image, element.buttonImage)

    def test_preview_geometry_unchanged(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        element.button = type("FakeButton", (), {"config": lambda self, **kwargs: None})()
        element.topColor = (0, 0, 0)
        element.bottomColor = (255, 255, 255)
        element._VideoDisplayElement__curFrameBBox = (0, 0, 40, 20)
        element._VideoDisplayElement__firstFrame = Image.new("RGB", (40, 20))
        with patch("PIL.ImageTk.PhotoImage") as photo:
            element.setButtonVideo(100, 10)
        self.assertEqual(photo.call_args.args[0].size, (30, 10))
