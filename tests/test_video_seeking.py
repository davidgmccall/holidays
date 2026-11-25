import unittest
from unittest.mock import Mock, patch

import cv2
from element.video_display import VideoDisplayElement
from video_fixtures import runtime_video


class VideoSeekingTests(unittest.TestCase):
    def setUp(self):
        self.element = runtime_video()
        self.decoder = Mock()
        self.element._VideoDisplayElement__video = self.decoder
        self.element.startIndex = 3
        self.element.stopIndex = 8

    def test_seek_preserves_exact_requested_index(self):
        for index in (0, 3, 8, 4.5):
            with self.subTest(index=index):
                self.element._seekFrame(index)
                self.decoder.set.assert_called_with(cv2.CAP_PROP_POS_FRAMES, index)

    def test_first_frame_restores_decoder_position(self):
        self.decoder.get.return_value = 5
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', return_value=('first', (1, 2, 3, 4))):
            self.assertEqual(self.element.firstFrame[0], 'first')
        self.assertEqual(self.decoder.set.call_args_list[-2].args, (cv2.CAP_PROP_POS_FRAMES, 3))
        self.assertEqual(self.decoder.set.call_args_list[-1].args, (cv2.CAP_PROP_POS_FRAMES, 5))

    def test_last_frame_restores_decoder_position(self):
        self.decoder.get.return_value = 6
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', return_value=('last', (1, 2, 3, 4))):
            self.assertEqual(self.element.lastFrame[0], 'last')
        self.assertEqual(self.decoder.set.call_args_list[-2].args, (cv2.CAP_PROP_POS_FRAMES, 8))
        self.assertEqual(self.decoder.set.call_args_list[-1].args, (cv2.CAP_PROP_POS_FRAMES, 6))
