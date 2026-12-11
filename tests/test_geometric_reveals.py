"""Headless geometry and lifecycle regression tests for the new reveals."""
import copy
import unittest
from unittest.mock import patch

from PIL import Image
from global_vars import Vars
from transition.reveal import REVEAL_NAMES, Reveal


class RevealTests(unittest.TestCase):
    def setUp(self):
        self.size = (35, 67)
        for name, value in zip(("DISPLAY_X_WIDTH", "DISPLAY_Y_HEIGHT"), self.size):
            patcher = patch.object(Vars, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.image = Image.new("RGB", self.size, "red")
        self.other = Image.new("RGB", (4, 7), "blue")

    def test_monotonic_reversible_masks_and_neighbor(self):
        for name in REVEAL_NAMES:
            with self.subTest(name=name):
                incoming = Reveal(name=name, steps=8, useOther=True)
                outgoing = Reveal(name=name, steps=8, useOther=True,
                                  direction=Vars.TRANSITION_OUT)
                previous = bytes(self.size[0] * self.size[1])
                for step in range(8):
                    first = incoming.display(self.image, *self.size, self.other)
                    second = outgoing.display(self.image, *self.size, self.other)
                    self.assertEqual(first.size, self.size)
                    self.assertTrue(incoming.active)
                    visible = first.tobytes()[::4]
                    hidden = second.tobytes()[::4]
                    self.assertTrue(all(a <= b for a, b in zip(previous, visible)))
                    self.assertTrue(all(a + b == 255 for a, b in zip(visible, hidden)))
                    if step == 0:
                        self.assertFalse(any(visible))
                    previous = visible
                    if step == 4:
                        incoming.stepAnimationBackward()
                        incoming.stepAnimationForward()
                        self.assertEqual(incoming.display(self.image, *self.size, self.other).tobytes(), first.tobytes())
                    incoming.stepAnimationForward()
                    outgoing.stepAnimationForward()
                self.assertTrue(any(previous))
                self.assertIsNone(incoming.display(self.image, *self.size))
                self.assertFalse(incoming.active)
                self.assertIsNone(outgoing.display(self.image, *self.size))

    def test_distinct_midpoints(self):
        frames = set()
        for name in REVEAL_NAMES:
            effect = Reveal(name=name, steps=2)
            effect.stepAnimationForward()
            frame = effect.display(self.image, *self.size)
            frames.add(frame.tobytes())
        self.assertEqual(len(frames), len(REVEAL_NAMES))

    def test_new_effect_geometry(self):
        def frame(name):
            effect = Reveal(name=name, steps=4)
            effect.stepAnimationForward()
            return effect.display(self.image, *self.size).getchannel("R")

        clock = frame("Clock Sweep")
        self.assertEqual(clock.getpixel((25, 10)), 255)
        self.assertEqual(clock.getpixel((5, 10)), 0)
        self.assertEqual(clock.getpixel((25, 55)), 0)
        diagonal = frame("Diagonal Wipe")
        self.assertEqual(diagonal.getpixel((0, 0)), 255)
        self.assertEqual(diagonal.getpixel((34, 66)), 0)
        feather = frame("Soft-edge Wipe")
        self.assertGreater(len(set(feather.tobytes())), 2)
        self.assertEqual(feather.getpixel((0, 0)), 255)
        self.assertEqual(feather.getpixel((34, 66)), 0)
        self.assertEqual(list(feather.crop((0, 0, 35, 1)).tobytes()),
                         sorted(feather.crop((0, 0, 35, 1)).tobytes(), reverse=True))

    def test_blank_fallback_alpha_and_inputs_unchanged(self):
        image = Image.new("RGBA", (3, 4), (255, 0, 0, 128))
        original = image.tobytes()
        effect = Reveal(steps=3, useOther=True, direction=Vars.TRANSITION_OUT)
        frame = effect.display(image, *self.size, background="#0000FF")
        self.assertEqual(frame.getpixel((0, 0)), (128, 0, 127, 255))
        self.assertEqual(image.tobytes(), original)
        self.assertEqual(self.other.getpixel((0, 0)), (0, 0, 255))
        effect.useOther = False
        self.assertEqual(effect.display(image, *self.size, self.other, (0, 255, 0)).getpixel((0, 0)), (128, 127, 0, 255))

    def test_zero_steps_edit_mode_missing_image_and_copy(self):
        for steps in (0, -1):
            self.assertIsNone(Reveal(steps=steps).display(self.image, *self.size))
        effect = Reveal(name="Diamond", steps=4)
        effect.display(self.image, *self.size)
        effect.stepAnimationForward()
        restored = copy.deepcopy(effect)
        self.assertEqual(restored.name, effect.name)
        self.assertEqual(restored.step, 0)
        self.assertIsNone(effect.display(None, *self.size))
        self.assertFalse(effect.active)
        with patch.object(Vars, "EDITMODE", True):
            self.assertIsNone(effect.display(self.image, *self.size))
        with self.assertRaises(ValueError):
            Reveal(name="Not a reveal")

    def test_tiny_display_and_empty_strips(self):
        with patch.object(Vars, "DISPLAY_X_WIDTH", 1), patch.object(Vars, "DISPLAY_Y_HEIGHT", 1):
            for name in REVEAL_NAMES:
                effect = Reveal(name=name, steps=4)
                effect.stepAnimationForward()
                self.assertEqual(effect.display(self.image, 1, 1).size, (1, 1))


if __name__ == "__main__":
    unittest.main()
