"""Video lifecycle regression tests using deterministic decoder frames."""
import copy
import unittest
from unittest.mock import Mock, PropertyMock, patch
import cv2
import numpy as np
from element.video_display import VideoDisplayElement
from video_fixtures import runtime_video
from global_vars import Vars
from display import Display
from playback_completion import should_advance_playlist


class VideoPlaybackLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.pos = 0
        self.decoder = Mock()
        self.decoder.get.side_effect = lambda prop: {
            cv2.CAP_PROP_FRAME_COUNT: 3, cv2.CAP_PROP_FRAME_WIDTH: 16,
            cv2.CAP_PROP_FRAME_HEIGHT: 8, cv2.CAP_PROP_POS_FRAMES: self.pos}[prop]
        self.decoder.set.side_effect = self.seek
        self.decoder.read.side_effect = self.read
        for name in ('DISPLAY_X_WIDTH', 'DISPLAY_Y_HEIGHT'):
            p = patch.object(Vars, name, 40)
            p.start()
            self.addCleanup(p.stop)
        p = patch('element.video_display.cv2.VideoCapture', return_value=self.decoder)
        p.start()
        self.addCleanup(p.stop)

    def seek(self, prop, index):
        self.assertEqual(prop, cv2.CAP_PROP_POS_FRAMES)
        self.pos = index
        return True

    def read(self):
        self.pos += 1
        return True, np.full((8, 16, 3), (0, 255, 0), dtype=np.uint8)

    def test_automatic_colors_and_metadata(self):
        for top, bottom in [(None, None), ('#ff0000', None), (None, '#0000ff')]:
            with self.subTest(top=top, bottom=bottom):
                v = VideoDisplayElement(data=b'video', topColor=top, bottomColor=bottom)
                self.assertEqual(v.topColor, (255, 0, 0) if top else (0, 255, 0))
                self.assertEqual(v.bottomColor, (0, 0, 255) if bottom else (0, 255, 0))
                self.assertEqual((v.videoWidth, v.videoHeight, v.maxIndex, v.curIndex), (16, 8, 2, 0))
                v.setRepeatCnt(4)
                self.assertIn('r#=4', repr(v))
                v.setForegroundColor('#ffffff')
                v.setBackgroundColor('#000000')
                self.assertEqual(v.topColor, (255, 255, 255))
                self.assertEqual(v.bottomColor, (0, 0, 0))
                self.assertEqual(v.getImage().getpixel((0, 0)), (255, 255, 255))
                self.assertIs(v.getImage(last=True), v.getImage(last=True))
                self.assertIsNone(v.getImage(first=False))
                self.assertEqual(self.pos, 0)
                self.assertEqual(len(list(v.convertVideoToImages())), 3)
                self.assertEqual(self.pos, 3)
                v.setVideo(None)
                self.decoder.release.assert_called()
                self.assertIsNone(v.video)
                self.assertIsNone(v.curFrame)
                self.pos = 0

    def test_outgoing_transition_and_current_frame(self):
        v = VideoDisplayElement(data=b'video', topColor='#000000', bottomColor='#000000')
        v.displayed = False
        v.transIn = Mock(active=False)
        v.transOut = Mock(active=False)
        display = Mock(width=40, height=40)
        self.assertIsNone(v.display(display))
        v.transOut.active = True
        anchor = v.getImage(last=True)
        self.assertIs(v.display(display), v.transOut.display.return_value)
        v.transOut.display.assert_called_once_with(anchor, 40, 40, display.getNextImage.return_value, v.bottomColor)

    def test_backward_repeat_boundary(self):
        v = VideoDisplayElement(data=b'video', topColor='#000000', bottomColor='#000000', repeat=2)
        v.video
        v.transIn = Mock(active=False)
        v.transOut = Mock(active=False)
        v.displayed = False
        v.stepAnimationBackward()
        self.assertEqual(v.currentRepeat, 1)
        self.assertEqual(self.pos, 2)
        self.assertIsNotNone(v.curFrame)

    def test_button_preview(self):
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        v = VideoDisplayElement(data=b'video', topColor='#000000', bottomColor='#000000', source='sample.mp4')
        v.video
        button = v.getButton(root, 200, 40)
        self.assertIs(button, v.button)
        self.assertIn('sample.mp4', button.cget('text'))
        self.assertIs(v.buttonVideo, v.buttonImage)


class VideoResourceLifecycleTests(unittest.TestCase):
    def test_release_is_idempotent_and_preserves_serialized_data(self):
        video = VideoDisplayElement(data=b'video', topColor='#000000', bottomColor='#000000')
        decoder = Mock()
        video._VideoDisplayElement__video = decoder
        snapshot = copy.deepcopy(video)
        video.releaseVideo()
        video.releaseVideo()
        decoder.release.assert_called_once_with()
        self.assertIsNone(video._VideoDisplayElement__video)
        self.assertIsNone(snapshot._VideoDisplayElement__video)
        self.assertEqual(snapshot.data, video.data)

    def test_shutdown_releases_playlist_video(self):
        controller = Display.__new__(Display)
        controller.root = Mock()
        controller.syncer = None
        video = VideoDisplayElement(data=b'video', topColor='#000000', bottomColor='#000000')
        decoder = Mock()
        video._VideoDisplayElement__video = decoder
        controller.displayElements = [object(), video]
        controller.quit()
        decoder.release.assert_called_once_with()
        controller.root.quit.assert_called_once_with()


class VideoRecoveryRegressionTests(unittest.TestCase):
    def setUp(self):
        self.element = runtime_video()
        self.element.startIndex = 1
        self.element.stopIndex = 3
        self.element.repeat = 2
        self.element.displayed = False
        self.element.bottomColor = (0, 0, 0)
        self.element.transIn = Mock(active=False, isNone=True)
        self.element.transOut = Mock(active=False, atEnd=False, isNone=True)
        self.decoder = Mock()
        self.decoder.get.return_value = 2
        self.element._VideoDisplayElement__video = self.decoder
        self.canvas = Mock(width=32, height=16)

    def test_forward_failure_returns_completion_signal(self):
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', return_value=(None, None)) as grab:
            self.element.stepAnimationForward()
            self.assertTrue(should_advance_playlist(self.element, self.element.display(self.canvas)))
            grab.assert_called_once()
        self.assertTrue(self.element.displayed)

    def test_backward_failure_returns_completion_signal(self):
        self.decoder.get.return_value = 3
        with patch.object(self.element, '_VideoDisplayElement__grabCurFrame', return_value=(None, None)):
            self.element.stepAnimationBackward()
        self.assertTrue(should_advance_playlist(self.element, self.element.display(self.canvas)))

    def test_incoming_anchor_failure_returns_completion_signal(self):
        self.element.transIn.active = True
        with patch.object(VideoDisplayElement, 'firstFrame', new_callable=PropertyMock, return_value=(None, None)):
            frame = self.element.display(self.canvas)
        self.assertTrue(should_advance_playlist(self.element, frame))
        self.element.transIn.reset.assert_called_once_with(active=False)
        self.element.transOut.reset.assert_called_once_with(active=False)

    def test_outgoing_anchor_failure_returns_completion_signal(self):
        self.element.displayed = True
        self.element.transOut.active = True
        with patch.object(VideoDisplayElement, 'lastFrame', new_callable=PropertyMock, return_value=(None, None)):
            frame = self.element.display(self.canvas)
        self.assertTrue(should_advance_playlist(self.element, frame))
        self.element.transOut.reset.assert_called_once_with(active=False)

    def test_valid_incoming_transition_does_not_advance_playlist(self):
        self.element.transIn.active = True
        self.element.transIn.display.return_value = 'transition frame'
        with patch.object(VideoDisplayElement, 'firstFrame', new_callable=PropertyMock, return_value=('image', None)):
            frame = self.element.display(self.canvas)
        self.assertFalse(should_advance_playlist(self.element, frame))
        self.element.transIn.reset.assert_not_called()

    def test_valid_outgoing_transition_does_not_advance_playlist(self):
        self.element.displayed = True
        self.element.transOut.active = True
        self.element.transOut.display.return_value = 'transition frame'
        with patch.object(VideoDisplayElement, 'lastFrame', new_callable=PropertyMock, return_value=('image', None)):
            frame = self.element.display(self.canvas)
        self.assertFalse(should_advance_playlist(self.element, frame))
        self.element.transOut.reset.assert_not_called()
