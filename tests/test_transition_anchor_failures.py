import unittest
from unittest.mock import Mock, PropertyMock, patch

from element.video_display import VideoDisplayElement
from video_fixtures import runtime_video


class TransitionAnchorFailureTests(unittest.TestCase):
    def setUp(self):
        self.element = runtime_video()
        self.element.displayed = False
        self.element.bottomColor = (0, 0, 0)
        self.element.transIn = Mock(active=False)
        self.element.transOut = Mock(active=False)
        self.display = Mock(width=32, height=16)

    def assert_skipped(self):
        self.assertTrue(self.element.displayed)
        self.assertIsNone(self.element.curFrame)
        self.element.transIn.reset.assert_called_once_with(active=False)
        self.element.transOut.reset.assert_called_once_with(active=False)

    def test_failed_incoming_anchor_skips_transition(self):
        self.element.transIn.active = True
        with patch.object(VideoDisplayElement, 'firstFrame', new_callable=PropertyMock, return_value=(None, None)):
            self.assertIsNone(self.element.display(self.display))
        self.element.transIn.display.assert_not_called()
        self.assert_skipped()

    def test_failed_outgoing_anchor_during_entry_skips_transition(self):
        self.element.transOut.active = True
        with patch.object(VideoDisplayElement, 'lastFrame', new_callable=PropertyMock, return_value=(None, None)):
            self.assertIsNone(self.element.display(self.display))
        self.element.transOut.display.assert_not_called()
        self.assert_skipped()

    def test_failed_outgoing_anchor_after_playback_skips_transition(self):
        self.element.displayed = True
        self.element.transOut.active = True
        with patch.object(VideoDisplayElement, 'lastFrame', new_callable=PropertyMock, return_value=(None, None)):
            self.assertIsNone(self.element.display(self.display))
        self.element.transOut.display.assert_not_called()
        self.assert_skipped()

    def test_valid_incoming_anchor_renders_unchanged(self):
        self.element.transIn.active = True
        self.element.transIn.display.return_value = 'transition frame'
        with patch.object(VideoDisplayElement, 'firstFrame', new_callable=PropertyMock, return_value=('image', None)):
            self.assertEqual(self.element.display(self.display), 'transition frame')
        self.element.transIn.display.assert_called_once_with(
            'image', 32, 16, self.display.getPrevImage.return_value, (0, 0, 0)
        )
        self.element.transIn.reset.assert_not_called()
        self.element.transOut.reset.assert_not_called()

    def test_valid_outgoing_anchor_renders_unchanged(self):
        self.element.displayed = True
        self.element.transOut.active = True
        self.element.transOut.display.return_value = 'outgoing frame'
        with patch.object(VideoDisplayElement, 'lastFrame', new_callable=PropertyMock, return_value=('last', None)):
            self.assertEqual(self.element.display(self.display), 'outgoing frame')
        self.element.transOut.display.assert_called_once_with(
            'last', 32, 16, self.display.getNextImage.return_value, (0, 0, 0)
        )
        self.element.transIn.reset.assert_not_called()
        self.element.transOut.reset.assert_not_called()
