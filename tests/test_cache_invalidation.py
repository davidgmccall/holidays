"""Phase 31: setter-driven cache invalidation without GUI dependencies."""
import unittest
from datetime import datetime
from PIL import Image
from element.text_display import TextDisplayElement
from element.until_display import UntilDisplayElement

class CacheInvalidationTests(unittest.TestCase):
    def test_text_style_setters_invalidate_image(self):
        element = TextDisplayElement()
        for method, value in [("setAdjYText", 2), ("setAntiAliasing", True),
                              ("setForegroundColor", "#123456"),
                              ("setBackgroundColor", "#654321")]:
            element.image = Image.new("RGB", (2, 2))
            getattr(element, method)(value)
            self.assertIsNone(element.image, method)

    def test_text_font_setters_invalidate_font_and_image(self):
        element = TextDisplayElement()
        for method, value in [("setFontPath", "some-font.ttf"), ("setAdjHeightText", 3)]:
            element.image = Image.new("RGB", (2, 2))
            element.font = object()
            getattr(element, method)(value)
            self.assertIsNone(element.image)
            self.assertIsNone(element.font)

    def test_countdown_style_invalidation_retains_text_key(self):
        element = UntilDisplayElement(data=datetime(2024, 12, 25))
        for method, value in [("setAdjYText", 2), ("setAntiAliasing", True),
                              ("setFontPath", "some-font.ttf"),
                              ("setForegroundColor", "#123456"),
                              ("setBackgroundColor", "#654321")]:
            element.image = Image.new("RGB", (2, 2))
            element.lastRenderedText = "cached"
            getattr(element, method)(value)
            self.assertIsNone(element.image, method)
            self.assertEqual(element.lastRenderedText, "cached")

    def test_countdown_content_invalidation_clears_text_key(self):
        element = UntilDisplayElement(data=datetime(2024, 12, 25))
        for method, value in [("setHolidayName", "New Year"),
                              ("setDate", datetime(2024, 1, 1))]:
            element.image = Image.new("RGB", (2, 2))
            element.lastRenderedText = "cached"
            getattr(element, method)(value)
            self.assertIsNone(element.image)
            self.assertIsNone(element.lastRenderedText)

if __name__ == "__main__":
    unittest.main()
