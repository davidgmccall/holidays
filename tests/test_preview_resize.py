import unittest
from PIL import Image
from element.display import DisplayElement


class PreviewResizeTests(unittest.TestCase):
    @staticmethod
    def old_resize(image, w, h):
        result = image.copy()
        orig = result.size
        result = result.resize((w, h), Image.LANCZOS)
        if (w, h) != orig and orig == result.size:
            result = result.resize((w, h), Image.BICUBIC)
        return result

    def test_landscape_pixels_match(self):
        image = Image.new("RGB", (64, 32))
        for y in range(32):
            for x in range(64):
                image.putpixel((x, y), (x * 3, y * 7, (x + y) * 2))
        expected = self.old_resize(image, 100, 50)
        actual = DisplayElement._resizePreview(image, 100, 50)
        self.assertEqual(actual.tobytes(), expected.tobytes())

    def test_portrait_pixels_match(self):
        image = Image.new("RGBA", (25, 60), (21, 72, 180, 140))
        self.assertEqual(DisplayElement._resizePreview(image, 20, 48).tobytes(),
                         self.old_resize(image, 20, 48).tobytes())

    def test_source_not_modified(self):
        image = Image.new("RGB", (20, 10), (15, 40, 90))
        before = image.tobytes()
        resized = DisplayElement._resizePreview(image, 40, 20)
        self.assertEqual(image.size, (20, 10))
        self.assertEqual(image.tobytes(), before)
        self.assertEqual(resized.size, (40, 20))

    def test_same_size_preview_is_independent(self):
        image = Image.new("RGBA", (20, 10), (15, 40, 90, 120))
        resized = DisplayElement._resizePreview(image, *image.size)
        self.assertEqual(resized.tobytes(), image.tobytes())
        resized.putpixel((0, 0), (0, 0, 0, 0))
        self.assertEqual(image.getpixel((0, 0)), (15, 40, 90, 120))
