"""Distortion geometry, endpoint, and playback lifecycle regressions."""
import copy
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
from global_vars import Vars
from transition.distortion import DISTORTION_EFFECTS, Distortion, render_effect


def sample(size, bg, fg):
    img = Image.new('RGBA', size, bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, size[0] // 2, size[1] // 3), fill=fg)
    draw.line((0, size[1]-1, size[0]-1, 0), fill=fg, width=3)
    return img


class DistortionTests(unittest.TestCase):
    def test_geometry_endpoints_and_distinct_midpoints(self):
        old = sample((73, 91), '#112233', '#ee9900')
        new = sample(old.size, '#337755', '#ffffff')
        midpoints = set()
        for name in DISTORTION_EFFECTS:
            with self.subTest(name=name):
                self.assertEqual(render_effect(name, old, new, 0).tobytes(), old.tobytes())
                self.assertEqual(render_effect(name, old, new, 1).tobytes(), new.tobytes())
                frame = render_effect(name, old, new, 0.5)
                self.assertEqual(frame.size, old.size)
                self.assertNotEqual(frame.tobytes(), old.tobytes())
                self.assertNotEqual(frame.tobytes(), new.tobytes())
                midpoints.add(frame.tobytes())
        self.assertEqual(len(midpoints), len(DISTORTION_EFFECTS))

    def test_tiny_and_odd_sizes(self):
        for size in ((1, 1), (1, 9), (9, 1), (5, 7), (17, 19)):
            old = Image.new('RGBA', size, 'red')
            new = Image.new('RGBA', size, 'blue')
            for name in DISTORTION_EFFECTS:
                with self.subTest(size=size, name=name):
                    for p in (0, .25, .5, .75, 1):
                        self.assertEqual(render_effect(name, old, new, p).size, size)
                    self.assertEqual(render_effect(name, old, new, 0).tobytes(), old.tobytes())
                    self.assertEqual(render_effect(name, old, new, 1).tobytes(), new.tobytes())

    def test_lifecycle_reverse_and_neighbor(self):
        size = (73, 91)
        old = sample(size, 'black', 'red')
        new = sample(size, 'blue', 'white')
        old_bytes, new_bytes = old.tobytes(), new.tobytes()
        with patch.multiple(Vars, DISPLAY_X_WIDTH=size[0], DISPLAY_Y_HEIGHT=size[1], EDITMODE=False):
            for name in DISTORTION_EFFECTS:
                incoming = Distortion(name=name, steps=4, useOther=True)
                outgoing = Distortion(name=name, steps=4, direction=Vars.TRANSITION_OUT, useOther=True)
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
            effect = Distortion(steps=4)
            self.assertEqual(effect.display(current, *size, neighbor, background).getpixel((0, 0)), (16, 32, 48, 255))
            effect.useOther = True
            self.assertEqual(effect.display(current, *size, None, background).getpixel((0, 0)), (16, 32, 48, 255))
            self.assertEqual(effect.display(current, *size, neighbor, background).getpixel((0, 0)), (8, 144, 24, 255))
            self.assertIsNone(effect.display(None, *size))
            with patch.object(Vars, 'EDITMODE', True):
                self.assertIsNone(effect.display(current, *size))
            for steps in (0, -1):
                self.assertIsNone(Distortion(steps=steps).display(current, *size))

    def test_wave_axes_and_uniform_color(self):
        from transition.distortion import _horizontal, _vertical
        import numpy as np
        x = np.array([[0.2, 0.4]], dtype=np.float32)
        y = np.array([[0.3, 0.5]], dtype=np.float32)
        sx, sy = _horizontal(x, y, 1, 0)
        self.assertFalse(np.array_equal(sx, x))
        self.assertTrue(np.array_equal(sy, y))
        sx, sy = _vertical(x, y, 1, 0)
        self.assertTrue(np.array_equal(sx, x))
        self.assertFalse(np.array_equal(sy, y))
        # Reflecting edges preserves uniform color, including on 1-pixel axes.
        for size in ((1, 9), (9, 1), (31, 47)):
            solid = Image.new('RGBA', size, (17, 33, 71, 255))
            for name in DISTORTION_EFFECTS:
                self.assertEqual(render_effect(name, solid, solid, .5).tobytes(), solid.tobytes())

    def test_distortions_differ_from_plain_crossfade(self):
        original = sample((73, 91), '#112233', '#ee9900')
        for name in DISTORTION_EFFECTS:
            with self.subTest(name=name):
                # Using identical layers isolates the geometric effect.
                frame = render_effect(name, original, original, .5)
                self.assertNotEqual(frame.tobytes(), original.tobytes())
                self.assertEqual(frame.tobytes(), render_effect(name, original, original, .5).tobytes())
