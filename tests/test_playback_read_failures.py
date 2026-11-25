import unittest
from unittest.mock import Mock, patch

from element.video_display import VideoDisplayElement
from video_fixtures import runtime_video


class PlaybackReadFailureTests(unittest.TestCase):
    def setUp(self):
        self.element = runtime_video()
        self.element.startIndex = 1
        self.element.stopIndex = 3
        self.element.repeat = 2
        self.element.displayed = False
        self.element.transIn = Mock(active=False)
        self.element.transOut = Mock(active=False, atEnd=False, isNone=False)
        self.decoder = Mock()
        self.decoder.get.return_value = 2
        self.element._VideoDisplayElement__video = self.decoder

    def assert_completed(self):
        self.assertTrue(self.element.displayed)
        self.assertIsNone(self.element.curFrame)
        self.assertEqual(self.element.currentRepeat, 0)
        self.element.transOut.reset.assert_called_once_with()
        self.element.transIn.reset.assert_called_once_with(active=False)

    def test_forward_failed_read_finishes_without_retry(self):
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', return_value=(None, None)) as read:
            self.element.stepAnimationForward()
        read.assert_called_once()
        self.assert_completed()

    def test_backward_failed_read_finishes_without_retry(self):
        self.decoder.get.return_value = 3
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', return_value=(None, None)) as read:
            self.element.stepAnimationBackward()
        read.assert_called_once()
        self.assert_completed()

    def test_forward_success_does_not_force_completion(self):
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', return_value=('frame', (0, 0, 1, 1))):
            self.element.stepAnimationForward()
        self.assertEqual(self.element.curFrame, 'frame')
        self.assertFalse(self.element.displayed)
        self.element.transOut.reset.assert_not_called()

    def test_backward_success_does_not_force_completion(self):
        self.decoder.get.return_value = 3
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', return_value=('frame', (0, 0, 1, 1))):
            self.element.stepAnimationBackward()
        self.assertEqual(self.element.curFrame, 'frame')
        self.assertFalse(self.element.displayed)
        self.element.transOut.reset.assert_not_called()
