import unittest
from unittest.mock import patch
from PIL import Image, ImageChops, ImageFilter
from element.until_display import UntilDisplayElement


class GlowCacheTests(unittest.TestCase):
    def test_cached_frames_match_uncached_and_invalidate(self):
        el = UntilDisplayElement(holidayName='Christmas')
        with patch.object(el, 'getDaysUntil', return_value=10):
            el.image, el._glowMask = el._renderCountdownImage(240, 120, True)
        def uncached(mask, radius):
            return ImageChops.subtract(mask.filter(ImageFilter.GaussianBlur(radius)), mask)
        for frame in range(-1, 49):
            el._glowFrame = frame
            actual = el._renderGlowFrame()
            with patch.object(el, '_cachedHalo', side_effect=uncached):
                expected = el._renderGlowFrame()
            self.assertEqual(actual.tobytes(), expected.tobytes())
        self.assertTrue(el._glowCache)
        el._glowMask = Image.new('L', el.image.size, 0)
        el._renderGlowFrame()
        self.assertIs(el._glowCacheMask, el._glowMask)
        self.assertTrue(all(mask.getbbox() is None for mask in el._glowCache.values()))
        el.setForegroundColor('#FF0000')
        self.assertFalse(el._glowCache)
        self.assertIsNone(el._glowCacheMask)
