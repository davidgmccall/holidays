import unittest
from unittest.mock import PropertyMock, patch

from PIL import Image
from element.video_display import VideoDisplayElement


class VideoPreviewFailures(unittest.TestCase):
    def test_unreadable_button_preview_has_descriptive_error(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        with patch.object(VideoDisplayElement, "firstFrame", new_callable=PropertyMock, return_value=(None, None)):
            with self.assertRaisesRegex(ValueError, "first video frame for button preview"):
                element.setButtonVideo(120, 32)

    def test_valid_button_preview_decodes_once(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        element.topColor = (0, 0, 0)
        element.bottomColor = (0, 0, 0)
        frame = Image.new("RGB", (80, 40), "red")
        with patch.object(VideoDisplayElement, "firstFrame", new_callable=PropertyMock, return_value=(frame, (0, 0, 80, 40))) as first:
            with patch.object(element, "_setButtonPreview") as preview:
                element.buttonImage = object()
                element.setButtonVideo(120, 20)
        self.assertEqual(first.call_count, 1)
        preview.assert_called_once()
        self.assertEqual(preview.call_args.args[0].size, (50, 20))

    def test_constructor_rejects_missing_frame_during_color_sampling(self):
        with patch.object(VideoDisplayElement, "firstFrame", new_callable=PropertyMock, return_value=(None, None)):
            with self.assertRaisesRegex(ValueError, "first video frame for color sampling"):
                VideoDisplayElement(data=b"bad video")

    def test_constructor_does_not_sample_when_both_colors_supplied(self):
        with patch.object(VideoDisplayElement, "firstFrame", new_callable=PropertyMock) as first:
            element = VideoDisplayElement(data=b"bad video", topColor="#000000", bottomColor="#FFFFFF")
        first.assert_not_called()
        self.assertEqual(element.bottomColor, (255, 255, 255))
