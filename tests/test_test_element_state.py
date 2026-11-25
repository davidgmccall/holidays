import unittest
from unittest.mock import patch

from element.test_display import TestDisplayElement


class TestRuntimeState(unittest.TestCase):
    def test_new_element_initializes_runtime_state(self):
        element = TestDisplayElement(duration=250)
        self.assertEqual((element.curX, element.curY, element.maxX, element.maxY), (0, 0, 0, 0))
        self.assertIsNone(element.image)
        self.assertIsNone(element.button)
        self.assertIsNone(element.buttonImage)
        self.assertEqual(element.duration, 250)

    def test_reload_discards_stale_runtime_objects(self):
        element = TestDisplayElement()
        element.curX, element.curY, element.maxX, element.maxY = (3, 4, 50, 60)
        element.image = object()
        element.button = object()
        element.buttonImage = object()
        element.__setstate__(700)
        self.assertEqual((element.curX, element.curY, element.maxX, element.maxY), (0, 0, 0, 0))
        self.assertIsNone(element.image)
        self.assertIsNone(element.button)
        self.assertIsNone(element.buttonImage)
        self.assertEqual(element.duration, 700)
        self.assertIsNone(element.transIn)
        self.assertIsNone(element.transOut)

    def test_serialized_state_is_unchanged(self):
        element = TestDisplayElement(duration=123)
        self.assertEqual(element.__getstate__(), 123)
        element.__setstate__(321)
        self.assertEqual(element.__getstate__(), 321)
