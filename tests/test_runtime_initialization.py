import unittest
from datetime import datetime
from element.text_display import TextDisplayElement
from element.until_display import UntilDisplayElement


class RuntimeInitializationTests(unittest.TestCase):
    def test_text_new_and_reloaded_have_same_runtime_state(self):
        element = TextDisplayElement(data="Hello")
        restored = TextDisplayElement.__new__(TextDisplayElement)
        restored.__setstate__(element.__getstate__())
        for name in ("padText", "offsetX", "textWidth", "textHeight", "font", "image", "button", "buttonImage"):
            self.assertEqual(getattr(element, name), getattr(restored, name), name)

    def test_text_reload_clears_cached_state(self):
        element = TextDisplayElement(data="Hello")
        state = element.__getstate__()
        element.image = object()
        element.font = object()
        element.buttonImage = object()
        element.__setstate__(state)
        self.assertIsNone(element.image)
        self.assertIsNone(element.font)
        self.assertIsNone(element.buttonImage)

    def test_until_new_and_reloaded_have_same_runtime_state(self):
        element = UntilDisplayElement(data=datetime(2026, 12, 25))
        restored = UntilDisplayElement.__new__(UntilDisplayElement)
        restored.__setstate__(element.__getstate__())
        for name in ("displayed", "lastRenderedText", "image", "button", "buttonImage"):
            self.assertEqual(getattr(element, name), getattr(restored, name), name)

    def test_until_reload_clears_cached_state(self):
        element = UntilDisplayElement(data=datetime(2026, 12, 25))
        state = element.__getstate__()
        element.lastRenderedText = "stale"
        element.image = object()
        element.buttonImage = object()
        element.__setstate__(state)
        self.assertIsNone(element.lastRenderedText)
        self.assertIsNone(element.image)
        self.assertIsNone(element.buttonImage)
