import unittest
from unittest.mock import Mock, patch

import cv2
from element.video_display import VideoDisplayElement
from video_fixtures import runtime_video


class DecoderFailureTests(unittest.TestCase):
    def setUp(self):
        self.element = runtime_video()
        self.element.startIndex = 1
        self.element.stopIndex = 3
        self.decoder = Mock()
        self.decoder.get.return_value = 2
        self.element._VideoDisplayElement__video = self.decoder

    def test_conversion_stops_on_failed_read_without_advancing_position(self):
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', return_value=(None, (0, 0, 0, 0))) as grab:
            self.assertEqual(list(self.element.convertVideoToImages()), [])
        grab.assert_called_once()

    def test_conversion_yields_successful_frames_then_stops_on_failure(self):
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', side_effect=[('frame', (0, 0, 1, 1)), (None, (0, 0, 0, 0))]):
            self.assertEqual(list(self.element.convertVideoToImages()), [('frame', (0, 0, 1, 1))])

    def test_first_preview_restores_position_after_decoder_exception(self):
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', side_effect=RuntimeError('decode failed')):
            with self.assertRaisesRegex(RuntimeError, 'decode failed'):
                _ = self.element.firstFrame
        self.decoder.set.assert_any_call(cv2.CAP_PROP_POS_FRAMES, 2)

    def test_last_preview_restores_position_after_decoder_exception(self):
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', side_effect=RuntimeError('decode failed')):
            with self.assertRaisesRegex(RuntimeError, 'decode failed'):
                _ = self.element.lastFrame
        self.decoder.set.assert_any_call(cv2.CAP_PROP_POS_FRAMES, 2)
