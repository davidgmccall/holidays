"""Regression coverage for transition persistence and frame compositing."""
import pickle
import unittest
from unittest.mock import patch

from PIL import Image
from global_vars import Vars
from transition.fader import Fader
from transition.random import Random
from transition.zoomer import Zoomer
from transition.transition import Transition


class TransitionEdgeTests(unittest.TestCase):
    def setUp(self):
        for name, value in [('EDITMODE', False), ('DISPLAY_X_WIDTH', 24),
                            ('DISPLAY_Y_HEIGHT', 24)]:
            patcher = patch.object(Vars, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.size = (24, 24)
        self.red = Image.new('RGB', self.size, 'red')
        self.blue = Image.new('RGB', (12, 12), 'blue')

    def test_fader_composites_resized_previous_frame(self):
        fade = Fader(steps=4, useOther=True)
        first = fade.display(self.red, *self.size, self.blue)
        self.assertEqual(first.size, self.size)
        self.assertEqual(first.getpixel((0, 0)), (0, 0, 255, 255))
        fade.stepAnimationForward()
        pixel = fade.display(self.red, *self.size, self.blue).getpixel((0, 0))
        self.assertGreater(pixel[0], 0)
        self.assertGreater(pixel[2], pixel[0])

    def test_transition_subclasses_round_trip(self):
        for cls in (Fader, Random, Zoomer):
            with self.subTest(cls=cls):
                original = cls(steps=4, useOther=True, direction=Vars.TRANSITION_OUT)
                original.stepAnimationForward()
                restored = pickle.loads(pickle.dumps(original))
                self.assertEqual(restored.steps, 4)
                self.assertEqual(restored.direction, Vars.TRANSITION_OUT)
                self.assertTrue(restored.useOther)
                self.assertEqual(restored.step, 0)
                self.assertEqual(restored.display(self.red, *self.size, self.blue).size, self.size)

    def test_zoom_resizes_source_and_fills_background(self):
        zoom = Zoomer(steps=4)
        zoom.stepAnimationForward()
        frame = zoom.display(self.blue, *self.size, background='#102030')
        self.assertEqual(frame.size, self.size)
        self.assertEqual(frame.getpixel((0, 0)), (16, 32, 48))
        self.assertEqual(frame.getpixel((12, 12)), (0, 0, 255))

    def test_transition_descriptions_and_default_render(self):
        transition = Transition(name='Example', duration=20, steps=4, useOther=True)
        self.assertEqual(str(transition), 'Example(20 ms, #4, Image)')
        self.assertEqual(repr(transition), '<Transition Example, 20 ms, #4, Image>')
        self.assertEqual(str(Transition()), 'None')
        self.assertIsNone(transition.display(self.red, *self.size))
        transition.setUseOther(False)
        self.assertTrue(transition.useOther)
