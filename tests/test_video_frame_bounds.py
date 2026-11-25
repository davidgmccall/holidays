import unittest
from unittest.mock import Mock, patch

import cv2
from element.video_display import VideoDisplayElement


class FrameBoundsTests(unittest.TestCase):
    def test_resolves_legacy_sentinels(self):
        self.assertEqual(VideoDisplayElement._resolveFrameRange(-1, -2, 8), (0, 7))
        self.assertEqual(VideoDisplayElement._resolveFrameRange(2, -1, 8), (2, 7))

    def test_explicit_last_frame_and_single_frame(self):
        self.assertEqual(VideoDisplayElement._resolveFrameRange(7, 7, 8), (7, 7))
        self.assertEqual(VideoDisplayElement._resolveFrameRange(-1, -2, 1), (0, 0))

    def test_rejects_out_of_bounds_indices(self):
        for start, stop, count in [(8, -2, 8), (0, 8, 8), (8, 9, 8), (2, -2, 2)]:
            with self.subTest(start=start, stop=stop, count=count):
                with self.assertRaises(ValueError):
                    VideoDisplayElement._resolveFrameRange(start, stop, count)

    def test_rejects_empty_video_and_reversed_range(self):
        for start, stop, count in [(-1, -2, 0), (0, 0, 0), (5, 4, 8)]:
            with self.subTest(start=start, stop=stop, count=count):
                with self.assertRaises(ValueError):
                    VideoDisplayElement._resolveFrameRange(start, stop, count)

    def test_failed_load_releases_decoder_without_mutating_range(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        element._initializeRuntimeState()
        element.data = b"video bytes"
        element.startIndex = 12
        element.stopIndex = -2
        decoder = Mock()
        decoder.isOpened.return_value = True
        decoder.get.return_value = 5
        with patch("element.video_display.cv2.VideoCapture", return_value=decoder):
            with self.assertRaises(ValueError):
                _ = element.video
        decoder.release.assert_called_once()
        self.assertEqual((element.startIndex, element.stopIndex), (12, -2))

    def test_valid_load_resolves_indices(self):
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        element._initializeRuntimeState()
        element.data = b"video bytes"
        element.startIndex = -1
        element.stopIndex = -2
        decoder = Mock()
        decoder.isOpened.return_value = True
        decoder.get.return_value = 5
        with patch("element.video_display.cv2.VideoCapture", return_value=decoder):
            self.assertIs(element.video, decoder)
        self.assertEqual((element.startIndex, element.stopIndex), (0, 4))

    def test_decoder_receives_complete_temporary_file(self):
        from pathlib import Path
        element = VideoDisplayElement.__new__(VideoDisplayElement)
        element._initializeRuntimeState()
        element.data = b"small buffered video payload"
        element.startIndex = -1
        element.stopIndex = -2
        decoder = Mock()
        decoder.isOpened.return_value = True
        decoder.get.return_value = 5
        def open_decoder(filename):
            self.assertEqual(Path(filename).read_bytes(), element.data)
            return decoder
        with patch("element.video_display.cv2.VideoCapture", side_effect=open_decoder):
            self.assertIs(element.video, decoder)
        element.releaseVideo()
