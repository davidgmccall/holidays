"""Headless rendering and lifecycle regression tests for visual transitions."""
import unittest
from unittest.mock import patch

from PIL import Image
from global_vars import Vars
from transition.scroller import Scroller
from transition.zoomer import Zoomer
from transition.random import Random


class VisualTransitionCoverageTests(unittest.TestCase):
    def setUp(self):
        self.size = (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT)
        self.image = Image.new('RGB', self.size, (200, 50, 30))
        self.other = Image.new('RGB', (28, 20), (20, 100, 150))

    def test_scroller_in_and_out_with_and_without_previous_frame(self):
        for direction in (Vars.TRANSITION_IN, Vars.TRANSITION_OUT):
            for use_other in (False, True):
                with self.subTest(direction=direction, use_other=use_other):
                    transition = Scroller(steps=4, direction=direction,
                                          xstep=1, ystep=0, useOther=use_other)
                    frame = transition.display(self.image, *self.size,
                                               self.other if use_other else None)
                    self.assertEqual(frame.size, self.size)
                    self.assertTrue(transition.active)
                    transition.stepAnimationForward()
                    self.assertEqual(transition.display(self.image, *self.size).size,
                                     self.size)
                    transition.reset(Vars.BACKWARDS)
                    self.assertEqual(transition.step, 3)
                    transition.stepAnimationForward()
                    self.assertIsNone(transition.display(self.image, *self.size))
                    self.assertFalse(transition.active)

    def test_scroller_state_and_json_include_direction_steps(self):
        transition = Scroller(steps=4, xstep=-1, ystep=1)
        state = transition.__getstate__()
        restored = Scroller()
        restored.__setstate__(state)
        self.assertEqual((restored.xstep, restored.ystep), (-1, 1))
        self.assertIn('"xstep": -1', restored.dumpJson())
        self.assertIn('"ystep": 1', restored.dumpJson())

    def test_zoomer_renders_both_directions_and_background_options(self):
        for direction in (Vars.TRANSITION_IN, Vars.TRANSITION_OUT):
            for use_other in (False, True):
                with self.subTest(direction=direction, use_other=use_other):
                    transition = Zoomer(steps=4, direction=direction,
                                        useOther=use_other)
                    frame = transition.display(self.image, *self.size,
                                               self.other if use_other else None,
                                               '#102030')
                    self.assertEqual(frame.size, self.size)
                    self.assertTrue(transition.active)
                    transition.reset(Vars.BACKWARDS)
                    transition.stepAnimationForward()
                    self.assertIsNone(transition.display(self.image, *self.size))

    def test_random_reveal_with_both_directions_and_other_frame(self):
        for direction in (Vars.TRANSITION_IN, Vars.TRANSITION_OUT):
            for use_other in (False, True):
                with self.subTest(direction=direction, use_other=use_other):
                    transition = Random(steps=4, direction=direction,
                                        useOther=use_other)
                    with patch('transition.random.random.shuffle'):
                        first = transition.display(self.image, *self.size,
                                                   self.other if use_other else None)
                        self.assertEqual(first.size, self.size)
                        transition.stepAnimationForward()
                        middle = transition.display(self.image, *self.size,
                                                    self.other if use_other else None)
                        self.assertEqual(middle.size, self.size)
                    transition.reset(Vars.BACKWARDS)
                    transition.stepAnimationForward()
                    self.assertIsNone(transition.display(self.image, *self.size))
                    self.assertFalse(transition.active)

    def test_random_reveal_matches_original_rectangle_selection(self):
        from PIL import ImageDraw
        from color import colorTuple

        for direction in (Vars.TRANSITION_IN, Vars.TRANSITION_OUT, Vars.NO_DIRECTION):
            for use_other in (False, True):
                transition = Random(steps=4, direction=direction, useOther=use_other)
                pixels = [(x, y) for x in range(0, self.size[0] - Vars.GRID_X_STEP_WIDTH + 1, Vars.GRID_X_STEP_WIDTH)
                          for y in range(0, self.size[1] - Vars.GRID_Y_STEP_HEIGHT + 1, Vars.GRID_Y_STEP_HEIGHT)]
                with patch('transition.random.random.shuffle'):
                    for step in range(4):
                        base = transition._prepareRGBAImage(self.other if use_other else self.image)
                        overlay = (transition._prepareRGBAImage(self.image) if use_other else
                                   Image.new('RGBA', self.size, (0, 0, 0, 0)))
                        color = colorTuple('#102030') + (0 if use_other else 255,)
                        draw = ImageDraw.Draw(overlay)
                        boundary = len(pixels) * step // 4
                        for count, (x, y) in enumerate(pixels):
                            if ((count >= boundary and direction == Vars.TRANSITION_IN) or
                                (count < boundary and direction == Vars.TRANSITION_OUT)):
                                draw.rectangle([(x, y), (x + Vars.GRID_X_STEP_WIDTH, y + Vars.GRID_Y_STEP_HEIGHT)],
                                               outline=color, fill=color)
                        expected = Image.alpha_composite(base, overlay)
                        actual = transition.display(self.image, *self.size, self.other if use_other else None, '#102030')
                        self.assertEqual(actual.tobytes(), expected.tobytes())
                        transition.stepAnimationForward()

    def test_edit_mode_and_missing_image_stop_rendering(self):
        for cls in (Scroller, Zoomer, Random):
            with self.subTest(transition=cls.__name__):
                transition = cls(steps=4)
                self.assertIsNone(transition.display(None, *self.size))
                with patch.object(Vars, 'EDITMODE', True):
                    self.assertIsNone(transition.display(self.image, *self.size))


if __name__ == '__main__':
    unittest.main()
