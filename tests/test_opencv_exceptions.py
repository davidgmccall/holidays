import unittest
from unittest.mock import Mock, patch

import cv2
import numpy as np

from element.video_display import VideoDisplayElement
from video_fixtures import runtime_video


class OpenCVReadExceptionTests(unittest.TestCase):
    def setUp(self):
        self.element = runtime_video()
        self.element.startIndex = 1
        self.element.stopIndex = 3
        self.element.repeat = 2
        self.element.displayed = False
        self.element.topColor = (0, 0, 0)
        self.element.bottomColor = (0, 0, 0)
        self.element.transIn = Mock(active=False)
        self.element.transOut = Mock(active=False, atEnd=False, isNone=False)
        self.decoder = Mock()
        self.decoder.get.return_value = 2
        self.decoder.read.side_effect = cv2.error('decoder failed')
        self.element._VideoDisplayElement__video = self.decoder

    def test_opencv_read_exception_returns_missing_frame(self):
        frame, bbox = self.element._VideoDisplayElement__grabCurFrame()
        self.assertIsNone(frame)
        self.assertEqual(len(bbox), 4)

    def test_forward_read_exception_finishes_playback(self):
        self.element.stepAnimationForward()
        self.assertTrue(self.element.displayed)
        self.assertIsNone(self.element.curFrame)
        self.element.transOut.reset.assert_called_once()

    def test_conversion_stops_after_read_exception(self):
        self.assertEqual(list(self.element.convertVideoToImages()), [])
        self.decoder.read.assert_called_once()

    def test_opencv_color_conversion_exception_returns_missing_frame(self):
        self.decoder.read.side_effect = None
        self.decoder.read.return_value = (True, np.zeros((2, 2, 3), dtype=np.uint8))
        with patch('element.video_display.cv2.cvtColor', side_effect=cv2.error('bad frame')):
            frame, bbox = self.element._VideoDisplayElement__grabCurFrame()
        self.assertIsNone(frame)
        self.assertEqual(len(bbox), 4)
