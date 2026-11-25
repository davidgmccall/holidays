import unittest
from unittest.mock import Mock, patch, PropertyMock
from threading import Event
from PIL import Image
from element.image_display import ImageDisplayElement
from element.text_display import TextDisplayElement
from syncer.syncer import Syncer
from global_vars import Vars


class AdditionalCoverage(unittest.TestCase):
    def test_gpio_handshakes(self):
        for left, states in [(True, [False, True]), (False, [False, True, True, False])]:
            with self.subTest(left=left), patch('syncer.syncer.LED', create=True) as led, patch('syncer.syncer.Button', create=True) as button:
                s = Syncer(left, outpin=17, inpin=18, simulate=False)
                led.assert_called_once_with(17)
                button.assert_called_once_with(18)
                type(s.insync).is_pressed = PropertyMock(side_effect=states)
                stop = Mock(); stop.is_set.return_value = False; stop.wait.return_value = False
                done = Event()
                (s._syncLeft if left else s._syncRight)(done, stop)
                self.assertTrue(done.is_set())
                s.outsync.off.assert_called_once()
                self.assertEqual(s.outsync.on.call_count, 2)

    def test_gpio_cancellation(self):
        for left, states in [(True, [False]), (False, [False]), (False, [True, True])]:
            for already_stopped in (True, False):
                with patch('syncer.syncer.LED', create=True), patch('syncer.syncer.Button', create=True):
                    s = Syncer(left, simulate=False)
                    type(s.insync).is_pressed = PropertyMock(side_effect=states)
                    stop = Mock(); stop.is_set.return_value = already_stopped; stop.wait.return_value = True
                    done = Event()
                    (s._syncLeft if left else s._syncRight)(done, stop)
                    self.assertFalse(done.is_set())
                    self.assertEqual(s.outsync.on.call_count, 1)

    def test_gpio_worker_dispatch(self):
        for left in (True, False):
            with patch('syncer.syncer.LED', create=True), patch('syncer.syncer.Button', create=True), patch('syncer.syncer.Thread') as thread:
                s = Syncer(left, simulate=False)
                s.sync(); s.sync()
                thread.assert_called_once()
                self.assertEqual(thread.call_args.kwargs['target'], s._syncLeft if left else s._syncRight)
                thread.return_value.start.assert_called_once()
                s.stop()

    def test_image_preview_and_resize(self):
        e = ImageDisplayElement(data=Image.new('RGB', (20, 10), 'red'))
        with patch.object(e, '_setButtonPreview') as preview, patch.object(e, '_createButton', return_value=40):
            e.getButton(None, 40, 20)
            self.assertEqual(preview.call_args.args[0].size, (50, 20))
            self.assertEqual(preview.call_args.args[0].getpixel((5,5)), (255,0,0,255))
        with patch.object(e, 'displayTransitionFrame', side_effect=lambda d, im: im):
            self.assertEqual(e.display(None).size, (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT))

    def test_drop_backward_boundaries(self):
        e = TextDisplayElement(data='A', wordsPerLine=True)
        e.transIn = Mock(active=False)
        e.transOut = Mock(active=False, isNone=False)
        e.wordDropDone = True
        e.stepAnimationBackward()
        self.assertFalse(e.wordDropDone)
        e.transOut.reset.assert_called_once_with(Vars.BACKWARDS, active=True)
        e.transOut.active = True
        e.transOut.atBegin = False
        e.stepAnimationBackward()
        e.transOut.stepAnimationBackward.assert_called_once()
        e.transOut.atBegin = True
        e.stepAnimationBackward()
        e.transOut.reset.assert_called_with(active=False)
        e.transOut.active = False
        e.dropFrame = 0
        e.stepAnimationBackward()
        e.transIn.reset.assert_called_with(Vars.BACKWARDS, active=True)
        e.transIn.active = True
        e.stepAnimationBackward()
        e.transIn.stepAnimationBackward.assert_called_once()
