import unittest
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
from element.text_display import TextDisplayElement
from transition import FadeIn, FadeOut, ScrollInEast, ScrollOutEast
from global_vars import Vars


class TextTransitionPlaybackTests(unittest.TestCase):
    def test_render_step_cycles_with_transitions(self):
        for drop in (False, True):
            for incoming, outgoing in ((FadeIn, FadeOut), (ScrollInEast, ScrollOutEast), (None, FadeOut), (FadeIn, None)):
                with self.subTest(drop=drop, incoming=incoming, outgoing=outgoing), patch.object(Vars, 'EDITMODE', False), patch.object(Vars, 'DISPLAY_X_WIDTH', 80), patch.object(Vars, 'DISPLAY_Y_HEIGHT', 40):
                    screen = SimpleNamespace(width=80, height=40, numPixelsX=80,
                        getPrevImage=lambda: Image.new('RGB', (80, 40)),
                        getNextImage=lambda: Image.new('RGB', (80, 40)),
                        getBackgroundColor=lambda: '#000000')
                    e = TextDisplayElement(data='Happy Holidays', wordsPerLine=drop,
                        transIn=incoming(steps=3) if incoming else None,
                        transOut=outgoing(steps=3) if outgoing else None)
                    for cycle in range(2):
                        progress = []
                        outgoing_seen = False
                        for _ in range(150):
                            frame = e.display(screen)
                            if frame is None:
                                break
                            if not e.transIn.active and not e.transOut.active:
                                progress.append(e.dropFrame if drop else e.offsetX)
                            outgoing_seen |= e.transOut.active
                            e.stepAnimationForward()
                        else:
                            self.fail('Text never completed')
                        self.assertGreater(len(set(progress)), 1)
                        if outgoing:
                            self.assertTrue(outgoing_seen)
                        e.stepAnimationForward()

    def test_drop_endpoints_and_independent_hold(self):
        for hold in (0, 100, 3000):
            with self.subTest(hold=hold), patch.object(Vars, 'EDITMODE', False), patch.object(Vars, 'DISPLAY_X_WIDTH', 80), patch.object(Vars, 'DISPLAY_Y_HEIGHT', 40):
                screen = SimpleNamespace(width=80, height=40, numPixelsX=80,
                    getPrevImage=lambda: Image.new('RGB', (80, 40)),
                    getNextImage=lambda: Image.new('RGB', (80, 40)),
                    getBackgroundColor=lambda: '#000000')
                e = TextDisplayElement(data='AB CD', wordsPerLine=True, duration=hold,
                    transIn=FadeIn(steps=3, duration=7), transOut=FadeOut(steps=3, duration=9))
                first = e.getImage(first=True)
                last = e.getImage(last=True)
                self.assertNotEqual(first.tobytes(), last.tobytes())
                self.assertIsNone(e.image)
                e.stepAnimationForward()  # controller steps before first paint
                self.assertEqual(e.transIn.step, 0)
                for _ in range(3):
                    e.display(screen)
                    self.assertEqual(e.image.tobytes(), first.tobytes())
                    self.assertEqual(e.getDuration(), 7)
                    e.stepAnimationForward()
                e.display(screen)
                e.stepAnimationForward()
                animation_frames = 0
                while e.dropFrame < e._dropEndFrame():
                    e.display(screen)
                    self.assertEqual(e.getDuration(), e.DROP_FRAME_DURATION)
                    self.assertFalse(e.transOut.active)
                    animation_frames += 1
                    e.stepAnimationForward()
                self.assertGreater(animation_frames, 0)
                self.assertEqual(e.display(screen).tobytes(), last.tobytes())
                self.assertEqual(e.getDuration(), hold)
                self.assertFalse(e.transOut.active)
                e.stepAnimationForward()
                self.assertTrue(e.transOut.active)
                e.display(screen)
                self.assertEqual(e.getDuration(), 9)
                self.assertEqual(e.image.tobytes(), last.tobytes())
                e.reset()
                self.assertEqual(e.dropFrame, 0)
                self.assertEqual(e.getImage(first=True).tobytes(), first.tobytes())

    def test_completed_drop_image_regenerated_after_edit(self):
        with patch.object(Vars, 'EDITMODE', False):
            screen = SimpleNamespace(width=80, height=40, numPixelsX=80)
            e = TextDisplayElement(data='AB CD', wordsPerLine=True, duration=3000)
            e.display(screen)
            e.dropFrame = e._dropEndFrame()
            e.display(screen)
            e.stepAnimationForward()
            self.assertTrue(e.wordDropDone)
            for setter, value in ((e.setForegroundColor, '#ff18ff'),
                                  (e.setBackgroundColor, '#123456'),
                                  (e.setAntiAliasing, True),
                                  (e.setAdjYText, 1),
                                  (e.setFontPath, e.fontPath)):
                with self.subTest(setter=setter.__name__):
                    setter(value)
                    self.assertIsNone(e.image)
                    self.assertIsNone(e.display(screen))
                    image = e.getImage()
                    self.assertEqual(image.size, (80, 40))
                    self.assertEqual(image.tobytes(), e.getImage(last=True).tobytes())
                    self.assertTrue(e.wordDropDone)
                    self.assertEqual(e.duration, 3000)

    def test_configurable_speed_and_persistence(self):
        import copy
        import io
        import json
        from load_hol_json import load_hol_json
        e = TextDisplayElement(data='AB', wordsPerLine=True, duration=3000,
                               animationSpeed=45)
        e._dropEndFrame(80, 40)
        self.assertEqual(e.getDuration(), 45)
        e.setAnimationSpeed(80)
        self.assertEqual(e.getDuration(), 80)
        e.dropFrame = e._dropEndFrame()
        self.assertEqual(e.getDuration(), 3000)
        self.assertEqual(copy.deepcopy(e).animationSpeed, 80)
        out = io.BytesIO()
        e.dumpJson(out)
        payload = json.loads(out.getvalue())
        self.assertEqual(load_hol_json(io.StringIO(json.dumps([payload])))[0].animationSpeed, 80)
        del payload['animationSpeed']
        self.assertEqual(load_hol_json(io.StringIO(json.dumps([payload])))[0].animationSpeed, 20)
        legacy = TextDisplayElement.__new__(TextDisplayElement)
        legacy.__setstate__(e.__getstate__()[:11])
        self.assertTrue(legacy.wordsPerLine)
        self.assertEqual(legacy.animationSpeed, 20)
        e.setAnimationSpeed(0)
        self.assertEqual(e.animationSpeed, 1)
        e.setAnimationSpeed(999)
        self.assertEqual(e.animationSpeed, 200)
