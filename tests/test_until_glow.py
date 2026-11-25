"""Animated countdown glow regression tests."""
import unittest
from datetime import datetime
from unittest.mock import patch
from element.until_display import UntilDisplayElement
from PIL import Image, ImageChops

class GlowTests(unittest.TestCase):
    def make_element(self):
        return UntilDisplayElement(data=datetime(2024, 12, 25), holidayName="Christmas")

    def test_glow_frame_changes_without_changing_text_pixels(self):
        el = self.make_element()
        with patch.object(el, 'getDaysUntil', return_value=10):
            el.image, el._glowMask = el._renderCountdownImage(240, 120, return_mask=True)
        el._glowFrame = 0
        a = el._renderGlowFrame()
        el._glowFrame = 12
        b = el._renderGlowFrame()
        self.assertNotEqual(a.tobytes(), b.tobytes())
        self.assertEqual(a.size, b.size)
        self.assertEqual(el.image.size, a.size)
        self.assertEqual(el._glowMask.getextrema()[1], 255)

    def test_glow_does_not_change_static_preview(self):
        el = self.make_element()
        with patch.object(el, 'getDaysUntil', return_value=5):
            preview = el._renderCountdownImage(120, 60)
        self.assertEqual(preview.size, (120, 60))
        self.assertFalse(isinstance(preview, tuple))

    def test_invalidation_and_reset(self):
        el = self.make_element()
        with patch.object(el, 'getDaysUntil', return_value=5):
            el.image, el._glowMask = el._renderCountdownImage(120, 60, return_mask=True)
        el.setForegroundColor('#FF0000')
        self.assertIsNone(el._glowMask)
        el._glowFrame = 10
        el.reset()
        self.assertEqual(el._glowFrame, 0)

    def test_frame_progression(self):
        el = self.make_element()
        el.stepAnimationForward()
        self.assertEqual(el._glowFrame, 1)
        el.stepAnimationBackward()
        self.assertEqual(el._glowFrame, 0)


class ShadowGlowTests(unittest.TestCase):
    def make_element(self):
        element = UntilDisplayElement(data=datetime(2024, 12, 25), holidayName="Christmas")
        with patch.object(element, "getDaysUntil", return_value=10):
            element.image, element._glowMask = element._renderCountdownImage(240, 120, return_mask=True)
        return element

    def test_shadow_and_glow_change_across_frames(self):
        element = self.make_element()
        element._glowFrame = 0
        first = element._renderGlowFrame()
        element._glowFrame = 12
        second = element._renderGlowFrame()
        self.assertNotEqual(first.tobytes(), second.tobytes())

    def test_glyphs_remain_crisp_and_same_color(self):
        element = self.make_element()
        for frame in (0, 12, 24, 36):
            element._glowFrame = frame
            output = element._renderGlowFrame()
            self.assertEqual(output.size, element.image.size)
            solid = element._glowMask.point(lambda v: 255 if v == 255 else 0)
            self.assertEqual(Image.composite(output, element.image, solid).tobytes(), element.image.tobytes())

    def test_no_mask_returns_original_image(self):
        element = self.make_element()
        element._glowMask = None
        self.assertIs(element._renderGlowFrame(), element.image)


    def test_all_glyph_pixels_exactly_match_original(self):
        element = self.make_element()
        ink = element._glowMask.point(lambda value: 255 if value else 0)
        for frame in (0, 12, 24, 36):
            element._glowFrame = frame
            output = element._renderGlowFrame()
            self.assertEqual(Image.composite(output, element.image, ink).tobytes(), element.image.tobytes())

    def test_halo_extends_outside_glyphs(self):
        element = self.make_element()
        output = element._renderGlowFrame()
        outside = element._glowMask.point(lambda value: 0 if value else 255)
        difference = ImageChops.difference(output, element.image)
        self.assertIsNotNone(Image.composite(difference, Image.new("RGB", output.size), outside).getbbox())
