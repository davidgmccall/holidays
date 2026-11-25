import unittest
from unittest.mock import Mock, patch

import cv2
from element.video_display import VideoDisplayElement


class DecoderInitializationTests(unittest.TestCase):
    def make_element(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        element._initializeRuntimeState()
        element.data = b"invalid or valid bytes"
        element.startIndex = -1
        element.stopIndex = -2
        return element

    def test_unopened_decoder_released_and_retry_possible(self):
        element = self.make_element()
        decoder = Mock()
        decoder.isOpened.return_value = False
        with patch("element.video_display.cv2.VideoCapture", return_value=decoder):
            with self.assertRaisesRegex(ValueError, "Unable to open"):
                _ = element.video
        decoder.release.assert_called_once()
        self.assertIsNone(element._VideoDisplayElement__video)
        self.assertEqual((element.startIndex, element.stopIndex), (-1, -2))

    def test_opencv_error_reading_metadata_releases_decoder(self):
        element = self.make_element()
        decoder = Mock()
        decoder.isOpened.return_value = True
        decoder.get.side_effect = cv2.error("corrupt metadata")
        with patch("element.video_display.cv2.VideoCapture", return_value=decoder):
            with self.assertRaisesRegex(ValueError, "Unable to initialize"):
                _ = element.video
        decoder.release.assert_called_once()
        self.assertIsNone(element._VideoDisplayElement__video)

    def test_constructor_exception_leaves_decoder_unset(self):
        element = self.make_element()
        with patch("element.video_display.cv2.VideoCapture", side_effect=cv2.error("bad input")):
            with self.assertRaisesRegex(ValueError, "Unable to initialize"):
                _ = element.video
        self.assertIsNone(element._VideoDisplayElement__video)

    def test_valid_decoder_still_resolves_frame_range(self):
        element = self.make_element()
        decoder = Mock()
        decoder.isOpened.return_value = True
        decoder.get.return_value = 10
        with patch("element.video_display.cv2.VideoCapture", return_value=decoder):
            self.assertIs(element.video, decoder)
        self.assertEqual((element.startIndex, element.stopIndex), (0, 9))
        decoder.release.assert_not_called()
