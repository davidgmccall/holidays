"""Phase 32: reset/reload must not retain stale visual or Tk caches."""
import unittest
from datetime import datetime
from PIL import Image
from element.text_display import TextDisplayElement
from element.until_display import UntilDisplayElement

class ReloadResetCacheTests(unittest.TestCase):
    def test_countdown_reset_discards_cached_pixels_and_text(self):
        element = UntilDisplayElement(data=datetime(2024, 12, 25))
        element.image = Image.new("RGB", (2, 2))
        element.lastRenderedText = "old countdown"
        element.reset()
        self.assertIsNone(element.image)
        self.assertIsNone(element.lastRenderedText)

    def test_text_reload_discards_render_and_button_caches(self):
        element = TextDisplayElement()
        state = element.__getstate__()
        element.image = Image.new("RGB", (2, 2))
        element.font = object()
        element.button = object()
        element.buttonImage = object()
        element.__setstate__(state)
        self.assertIsNone(element.image)
        self.assertIsNone(element.font)
        self.assertIsNone(element.button)
        self.assertIsNone(element.buttonImage)

    def test_countdown_reload_discards_render_and_button_caches(self):
        element = UntilDisplayElement(data=datetime(2024, 12, 25))
        state = element.__getstate__()
        element.image = Image.new("RGB", (2, 2))
        element.lastRenderedText = "old countdown"
        element.button = object()
        element.buttonImage = object()
        element.__setstate__(state)
        self.assertIsNone(element.image)
        self.assertIsNone(element.lastRenderedText)
        self.assertIsNone(element.button)
        self.assertIsNone(element.buttonImage)
