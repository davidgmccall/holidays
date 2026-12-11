"""Motion geometry, endpoint, and playback lifecycle regressions."""
import copy
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
from global_vars import Vars
from transition.motion import MOTION_EFFECTS, Motion


def sample(size, bg, fg):
    img = Image.new('RGBA', size, bg)
    ImageDraw.Draw(img).rectangle((0, 0, size[0] // 2, size[1] // 3), fill=fg)
    return img


class MotionTests(unittest.TestCase):
    def test_geometry_endpoints_and_distinct_midpoints(self):
        old = sample((73, 91), '#112233', '#ee9900')
        new = sample(old.size, '#337755', '#ffffff')
        midpoints = set()
        for name, render in MOTION_EFFECTS.items():
            with self.subTest(name=name):
                self.assertEqual(render(old, new, 0).tobytes(), old.tobytes())
                self.assertEqual(render(old, new, 1).tobytes(), new.tobytes())
                frame = render(old, new, 0.5)
                self.assertEqual(frame.size, old.size)
                self.assertNotEqual(frame.tobytes(), old.tobytes())
                self.assertNotEqual(frame.tobytes(), new.tobytes())
                midpoints.add(frame.tobytes())
        self.assertEqual(len(midpoints), len(MOTION_EFFECTS))

    def test_tiny_and_odd_sizes(self):
        for size in ((1, 1), (1, 9), (9, 1), (5, 7), (17, 19)):
            old = Image.new('RGBA', size, 'red')
            new = Image.new('RGBA', size, 'blue')
            for name, render in MOTION_EFFECTS.items():
                with self.subTest(size=size, name=name):
                    for p in (0, .25, .5, .75, 1):
                        self.assertEqual(render(old, new, p).size, size)
                    self.assertEqual(render(old, new, 0).tobytes(), old.tobytes())
                    self.assertEqual(render(old, new, 1).tobytes(), new.tobytes())

    def test_lifecycle_reverse_and_neighbor(self):
        size = (73, 91)
        old = sample(size, 'black', 'red')
        new = sample(size, 'blue', 'white')
        old_bytes, new_bytes = old.tobytes(), new.tobytes()
        with patch.multiple(Vars, DISPLAY_X_WIDTH=size[0], DISPLAY_Y_HEIGHT=size[1], EDITMODE=False):
            for name in MOTION_EFFECTS:
                incoming = Motion(name=name, steps=4, useOther=True)
                outgoing = Motion(name=name, steps=4, direction=Vars.TRANSITION_OUT, useOther=True)
                frames = []
                for step in range(4):
                    a = incoming.display(new, *size, otherImage=old)
                    b = outgoing.display(old, *size, otherImage=new)
                    self.assertEqual(a.tobytes(), b.tobytes())
                    self.assertTrue(incoming.active)
                    frames.append(a.tobytes())
                    incoming.stepAnimationForward()
                    outgoing.stepAnimationForward()
                self.assertIsNone(incoming.display(new, *size, otherImage=old))
                self.assertFalse(incoming.active)
                incoming.reset(Vars.BACKWARDS)
                for expected in reversed(frames):
                    self.assertEqual(incoming.display(new, *size, otherImage=old).tobytes(), expected)
                    incoming.stepAnimationBackward()
                clone = copy.copy(outgoing)
                self.assertEqual(clone.dumpJson(), outgoing.dumpJson())
                self.assertEqual(clone.step, 0)
        self.assertEqual(old.tobytes(), old_bytes)
        self.assertEqual(new.tobytes(), new_bytes)

    def test_background_resize_transparency_and_disabled_paths(self):
        size = (10, 12)
        current = Image.new('RGBA', (3, 2), (255, 0, 0, 0))
        neighbor = Image.new('RGBA', (4, 6), (0, 255, 0, 128))
        background = '#102030'
        with patch.multiple(Vars, DISPLAY_X_WIDTH=size[0], DISPLAY_Y_HEIGHT=size[1], EDITMODE=False):
            effect = Motion(steps=4)
            self.assertEqual(effect.display(current, *size, neighbor, background).getpixel((0, 0)), (16, 32, 48, 255))
            effect.useOther = True
            self.assertEqual(effect.display(current, *size, None, background).getpixel((0, 0)), (16, 32, 48, 255))
            self.assertEqual(effect.display(current, *size, neighbor, background).getpixel((0, 0)), (8, 144, 24, 255))
            self.assertIsNone(effect.display(None, *size))
            with patch.object(Vars, 'EDITMODE', True):
                self.assertIsNone(effect.display(current, *size))
            for steps in (0, -1):
                self.assertIsNone(Motion(steps=steps).display(current, *size))
