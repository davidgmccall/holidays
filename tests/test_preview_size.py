import unittest
from element.display import DisplayElement


class PreviewSizeTests(unittest.TestCase):
    def test_landscape_preview(self):
        self.assertEqual(DisplayElement._previewWidth((1920, 1080), 90), 160)

    def test_portrait_preview(self):
        self.assertEqual(DisplayElement._previewWidth((1080, 1920), 160), 90)

    def test_integer_truncation_matches_existing_behavior(self):
        self.assertEqual(DisplayElement._previewWidth((100, 60), 37), 61)
