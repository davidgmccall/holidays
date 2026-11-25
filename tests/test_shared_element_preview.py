import copy
import unittest
from PIL import Image
from element.image_display import ImageDisplayElement
from element.text_display import TextDisplayElement
from element.until_display import UntilDisplayElement
from element.test_display import TestDisplayElement
from global_vars import Vars

class SharedPreviewTests(unittest.TestCase):
    def test_snapshot_discards_preview_references(self):
        elements = [ImageDisplayElement(Image.new('RGB', (Vars.PREFERRED_IMAGE_X_WIDTH, Vars.PREFERRED_IMAGE_Y_HEIGHT)), source='example.png'), TextDisplayElement(), UntilDisplayElement(), TestDisplayElement()]
        for element in elements:
            with self.subTest(element=type(element).__name__):
                element.button = object()
                element.buttonImage = object()
                restored = copy.deepcopy(element)
                self.assertIsNone(restored.button)
                self.assertIsNone(restored.buttonImage)
                self.assertIsNotNone(element.button)
                self.assertIsNotNone(element.buttonImage)
                self.assertEqual(restored.duration, element.duration)
                if isinstance(element, ImageDisplayElement):
                    self.assertEqual(restored.source, element.source)
