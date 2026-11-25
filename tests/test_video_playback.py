"""Exercise video playback and frame rendering with a deterministic decoder."""
import unittest
from unittest.mock import Mock, patch
import cv2
import numpy as np
from element.video_display import VideoDisplayElement
from global_vars import Vars


class VideoPlaybackTests(unittest.TestCase):
    def setUp(self):
        self.v = VideoDisplayElement(data=b'video', startIndex=0, stopIndex=2,
                                     repeat=2, topColor='#ff0000', bottomColor='#0000ff')
        self.pos = 0
        self.frame = np.full((8, 16, 3), (0, 255, 0), dtype=np.uint8)
        self.decoder = Mock()
        self.decoder.get.side_effect = lambda prop: self.pos
        self.decoder.set.side_effect = self.seek
        self.decoder.read.side_effect = self.read
        self.v._VideoDisplayElement__video = self.decoder
        self.v.displayed = False
        self.v.transIn = Mock(active=False, isNone=True, atEnd=False, atBegin=False)
        self.v.transOut = Mock(active=False, isNone=True, atEnd=False, atBegin=False)
        for name, value in [('DISPLAY_X_WIDTH', 40), ('DISPLAY_Y_HEIGHT', 40)]:
            p = patch.object(Vars, name, value)
            p.start()
            self.addCleanup(p.stop)

    def seek(self, prop, index):
        self.assertEqual(prop, cv2.CAP_PROP_POS_FRAMES)
        self.pos = index
        return True

    def read(self):
        self.pos += 1
        return True, self.frame.copy()

    def test_forward_repeats_and_completion(self):
        for i in range(6):
            self.v.stepAnimationForward()
            self.assertEqual(self.v.displayed, i == 5)
            self.assertEqual(self.pos, (i + 1) % 3)
            self.assertEqual(self.v.currentRepeat, 1 if 2 <= i < 5 else 0)
        self.v.transIn.reset.assert_called_once_with(active=True)
        self.v.transOut.reset.assert_called_once_with()

    def test_backward_seek_and_start_boundary(self):
        self.pos = 3
        self.v.stepAnimationBackward()
        self.assertEqual(self.pos, 2)
        self.v.stepAnimationBackward()
        self.assertEqual(self.pos, 1)
        self.v.stepAnimationBackward()
        self.v.transIn.reset.assert_called_once_with(Vars.BACKWARDS)
        self.assertTrue(self.v.displayed)

    def test_forward_transition_boundaries(self):
        v = self.v
        v.transIn.active = True
        v.stepAnimationForward()
        v.transIn.stepAnimationForward.assert_called_once()
        v.transIn.atEnd = True
        v.stepAnimationForward()
        v.transIn.reset.assert_called_with(active=False)
        v.transOut.reset.assert_called_with(active=False)
        v.transIn.active = False
        v.transOut.active = True
        v.stepAnimationForward()
        self.assertTrue(v.displayed)
        v.transOut.stepAnimationForward.assert_called_once()
        v.transOut.active = False
        v.transOut.atEnd = True
        v.stepAnimationForward()
        self.assertFalse(v.displayed)
        self.assertEqual(self.pos, 0)
        v.transOut.atEnd = False
        v.transOut.isNone = False
        self.pos = 3
        v.transOut.reset.reset_mock()
        v.stepAnimationForward()
        v.transOut.reset.assert_called_once_with()

    def test_backward_transition_boundaries(self):
        v = self.v
        v.transIn.active = True
        v.stepAnimationBackward()
        v.transIn.stepAnimationBackward.assert_called_once()
        v.transIn.atBegin = True
        v.stepAnimationBackward()
        v.transIn.reset.assert_called_with(Vars.BACKWARDS, active=False)
        v.transIn.active = False
        v.transOut.active = True
        v.stepAnimationBackward()
        v.transOut.stepAnimationBackward.assert_called_once()
        v.transOut.atBegin = True
        v.stepAnimationBackward()
        self.assertEqual(self.pos, 2)
        self.assertFalse(v.displayed)
        v.transOut.reset.assert_called_with(Vars.BACKWARDS, active=False)

    def test_render_letterbox_and_crop(self):
        image, bbox = self.v.firstFrame
        self.assertEqual(bbox, (0, 10, 40, 30))
        self.assertEqual(image.getpixel((0, 0)), (255, 0, 0))
        self.assertEqual(image.getpixel((20, 20)), (0, 255, 0))
        self.assertEqual(image.getpixel((0, 39)), (0, 0, 255))
        self.v.setCropLeft(5)
        self.v.setCropRight(5)
        self.v.setCropTop(1)
        self.v.setCropBottom(1)
        image, bbox = self.v.firstFrame
        self.assertEqual(bbox, (0, 0, 40, 40))
        self.assertEqual(image.getpixel((0, 0)), (0, 255, 0))
        self.v.setCropRight(7)
        image, bbox = self.v.firstFrame
        self.assertEqual(bbox, (7, 0, 33, 40))
        self.assertEqual(self.pos, 0)

    def test_crop_geometry_boundaries(self):
        self.frame = np.full((10, 20, 3), (0, 255, 0), dtype=np.uint8)
        for crops, bbox in (
            ((10, 10, 0, 0), (18, 0, 22, 40)),
            ((0, 0, 5, 5), (0, 19, 40, 21)),
            ((100, 100, 100, 100), (0, 0, 40, 40)),
            ((-5, -5, -5, -5), (0, 10, 40, 30)),
            ((0, 20, 0, 0), (18, 0, 22, 40)),
        ):
            with self.subTest(crops=crops):
                self.v.cropLeft, self.v.cropRight, self.v.cropTop, self.v.cropBottom = crops
                image, actual = self.v._VideoDisplayElement__grabCurFrame()
                self.assertEqual(actual, bbox)
                self.assertEqual(image.size, (40, 40))
                self.assertEqual(image.getpixel(bbox[:2]), (0, 255, 0))
        self.frame = np.full((1, 1, 3), (0, 255, 0), dtype=np.uint8)
        image, bbox = self.v._VideoDisplayElement__grabCurFrame()
        self.assertEqual(bbox, (0, 0, 40, 40))

    def test_fit_geometry_boundaries(self):
        for width, height, bbox in (
            (40, 40, (0, 0, 40, 40)),
            (40, 8, (0, 16, 40, 24)),
            (8, 40, (16, 0, 24, 40)),
            (40, 80, (10, 0, 30, 40)),
            (80, 40, (0, 10, 40, 30)),
            (100, 1, (0, 19, 40, 20)),
            (1, 100, (19, 0, 20, 40)),
        ):
            with self.subTest(width=width, height=height):
                self.frame = np.full((height, width, 3), (0, 255, 0), dtype=np.uint8)
                image, actual = self.v._VideoDisplayElement__grabCurFrame()
                self.assertEqual(actual, bbox)
                self.assertEqual(image.size, (40, 40))
                self.assertEqual(image.getpixel(bbox[:2]), (0, 255, 0))

    def test_decoder_errors_finish_playback(self):
        for read in (Mock(side_effect=cv2.error('read failed')), Mock(return_value=(True, None))):
            with self.subTest(read=read):
                self.decoder.read = read
                self.v.displayed = False
                self.v.stepAnimationForward()
                self.assertTrue(self.v.displayed)
                self.assertIsNone(self.v.curFrame)
                self.assertEqual(self.v.currentRepeat, 0)
