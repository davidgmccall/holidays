"""Regression tests for cancellation, reverse playback and image creation."""
import unittest
from threading import Event
from unittest.mock import Mock, patch
from PIL import Image
from display import Display
from element.video_display import VideoDisplayElement
from syncer.syncer import Syncer
from global_vars import Vars


class RemainingContracts(unittest.TestCase):
    def test_right_cancellation_before_handshake(self):
        for already_stopped in (True, False):
            with self.subTest(already_stopped=already_stopped):
                stop = Mock()
                stop.is_set.return_value = already_stopped
                stop.wait.return_value = True
                done = Event()
                with patch('syncer.syncer.os.path.isdir', return_value=False), \
                        patch('syncer.syncer.os.makedirs') as mkdir:
                    Syncer(False, simulate=True)._syncSimulateRight(done, stop)
                self.assertFalse(done.is_set())
                mkdir.assert_not_called()
                self.assertEqual(stop.wait.call_count, int(not already_stopped))

    def test_left_wait_retries_and_completed_state_persists(self):
        sync = Syncer(True, simulate=True)
        stop = Mock()
        stop.is_set.return_value = False
        stop.wait.return_value = False
        done = sync._Syncer__synced
        with patch('syncer.syncer.os.path.isdir', side_effect=[False, True]), \
                patch('syncer.syncer.os.makedirs'), patch('syncer.syncer.os.rmdir') as remove:
            sync._syncSimulateLeft(done, stop)
        stop.wait.assert_called_once_with(Vars.SIMULATE_WAIT)
        remove.assert_called_once_with(Vars.SIMULATE_LEFT)
        self.assertTrue(sync.synced())
        self.assertFalse(sync.syncing())

    def test_reverse_video_starts_incoming_transition(self):
        e = VideoDisplayElement.__new__(VideoDisplayElement)
        e._initializeRuntimeState()
        e.startIndex = 3
        e.displayed = False
        e.transIn = Mock(active=False, isNone=False)
        e.transOut = Mock(active=False)
        e._VideoDisplayElement__video = Mock()
        e.video.get.return_value = 4
        e.stepAnimationBackward()
        e.transIn.reset.assert_called_once_with(Vars.BACKWARDS)
        e.transOut.reset.assert_not_called()
        self.assertFalse(e.displayed)

    def test_reverse_video_completes_at_repeat_limit(self):
        e = VideoDisplayElement.__new__(VideoDisplayElement)
        e._initializeRuntimeState()
        e.startIndex, e.stopIndex, e.repeat = 0, 2, 1
        e.displayed = False
        e.transIn = Mock(active=False)
        e.transOut = Mock(active=False)
        e._VideoDisplayElement__video = Mock()
        e.video.get.side_effect = [2, 2, 3]
        e._VideoDisplayElement__grabCurFrame = Mock(return_value=(Image.new("RGB", (2, 2)), None))
        e._VideoDisplayElement__currentRepeat = 0
        e.stepAnimationBackward()
        self.assertTrue(e.displayed)
        self.assertEqual(e._VideoDisplayElement__currentRepeat, 0)

    def test_add_image_paints_missing_canvas(self):
        c = Display.__new__(Display)
        c.animate = False
        c.inSaveUndo = True
        c.cancelUndo = False
        c.setAnimation = Mock()
        c.image = None
        c.paint = Mock(side_effect=lambda: setattr(c, 'image', Image.new('RGB', (4, 4), 'red')))
        c.width = c.height = 4
        c.duration = 100
        c.getForegroundColor = Mock(return_value='#ffffff')
        c.getBackgroundColor = Mock(return_value='#000000')
        c.displayElements = []
        c.removeTest = Mock()
        c.setDisplayElement = Mock()
        c.addImage()
        c.paint.assert_called_once_with()
        self.assertEqual(c.displayElements[0].getImage().getpixel((0, 0)), (255, 0, 0))
        c.setDisplayElement.assert_called_once_with(0)
