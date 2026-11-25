import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
from element.display import DisplayElement
from global_vars import Vars
from transition.transition import Transition


class SharedImageTests(unittest.TestCase):
    def test_media_preview_matches_original_pixels(self):
        for mode in ('RGB', 'RGBA'):
            for size in ((12, 6), (6, 12)):
                with self.subTest(mode=mode, size=size):
                    source = Image.new(mode, size, 'purple')
                    source.putpixel((0, 0), (1, 2, 3) if mode == 'RGB' else (1, 2, 3, 40))
                    before = source.tobytes()
                    h = 18
                    w = int(h * size[0] / size[1])
                    expected = Image.new('RGBA', (w + 10, h), 'red')
                    draw = ImageDraw.Draw(expected)
                    draw.rectangle((w + 1, h // 2, w + 10, h), fill='blue', outline='blue')
                    draw.line((w + 1, 0, w + 1, h), fill='#00000000', width=5)
                    draw.line((w + 1, h // 2, w + 10, h // 2), fill='#00000000', width=5)
                    expected.paste(source.copy().resize((w, h), Image.LANCZOS))
                    actual = DisplayElement()._buildMediaPreview(source, h, '#ff0000', '#0000ff')
                    self.assertEqual(actual.size, expected.size)
                    self.assertEqual(actual.tobytes(), expected.tobytes())
                    self.assertEqual(source.tobytes(), before)

    def test_fit_display_image_preserves_mode_and_native_size(self):
        with patch.object(Vars, 'DISPLAY_X_WIDTH', 8), patch.object(Vars, 'DISPLAY_Y_HEIGHT', 6):
            for mode in ('RGB', 'RGBA'):
                source = Image.new(mode, (4, 3), 'red')
                before = source.tobytes()
                fitted = Transition._fitDisplayImage(source)
                self.assertEqual(fitted.mode, mode)
                self.assertEqual(fitted.tobytes(), source.resize((8, 6), Image.NEAREST).tobytes())
                self.assertEqual(source.tobytes(), before)
                self.assertIs(Transition._fitDisplayImage(fitted), fitted)
