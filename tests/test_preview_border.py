import unittest
from PIL import Image
from element.display import DisplayElement


class PreviewBorderTests(unittest.TestCase):
    def test_shared_border_matches_previous_drawing(self):
        from PIL import ImageDraw
        for w, h in ((20, 30), (100, 60), (75, 31)):
            expected = Image.new("RGBA", (w + 10, h), (30, 40, 50, 255))
            actual = expected.copy()
            draw = ImageDraw.Draw(expected)
            color = (10, 20, 30, 255)
            draw.rectangle((w + 1, h // 2, w + 10, h), fill=color, outline=color)
            draw.line((w + 1, 0, w + 1, h), fill="#00000000", width=5)
            draw.line((w + 1, h // 2, w + 10, h // 2), fill="#00000000", width=5)
            DisplayElement._drawPreviewBorder(actual, w, h, color)
            self.assertEqual(actual.tobytes(), expected.tobytes())

    def test_border_preserves_image_size(self):
        image = Image.new("RGBA", (50, 40), "white")
        DisplayElement._drawPreviewBorder(image, 40, 40, "black")
        self.assertEqual(image.size, (50, 40))

    def test_both_elements_use_shared_helper(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1] / "element"
        for name in ("image_display.py", "video_display.py"):
            self.assertIn("self._buildMediaPreview(", (root / name).read_text())


if __name__ == "__main__":
    unittest.main()
