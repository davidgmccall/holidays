import unittest
from unittest.mock import patch

from element.video_display import VideoDisplayElement


class VideoBackgroundTests(unittest.TestCase):
    def test_template_reuse_and_independent_frames(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        element._initializeRuntimeState()
        element.topColor = (10, 20, 30)
        element.bottomColor = (40, 50, 60)
        first = element._frameBackground(8, 6)
        first.putpixel((0, 0), (0, 0, 0))
        with patch('element.video_display.ImageDraw.Draw') as draw:
            second = element._frameBackground(8, 6)
            draw.assert_not_called()
        self.assertEqual(second.getpixel((0, 0)), element.topColor)
        self.assertEqual(second.getpixel((0, 3)), element.topColor)
        self.assertEqual(second.getpixel((0, 4)), element.bottomColor)
        element.topColor = (70, 80, 90)
        third = element._frameBackground(8, 6)
        self.assertEqual(third.getpixel((0, 0)), element.topColor)
        self.assertEqual(second.getpixel((0, 0)), (10, 20, 30))
        self.assertEqual(element._frameBackground(10, 8).size, (10, 8))
