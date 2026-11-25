import unittest
from unittest.mock import patch
from element.text_display import TextDisplayElement


class TextCacheTests(unittest.TestCase):
    def test_color_edits_reuse_masks_and_render_new_pixels(self):
        element = TextDisplayElement(data='A B', wordsPerLine=True,
                                     foregroundColor='#ffffff', backgroundColor='#000000')
        element.dropFrame = element._dropEndFrame(80, 40)
        original = element._renderWordDrop(80, 40)
        layout = element._letterLayout
        with patch.object(element, '_buildLetterLayout', wraps=element._buildLetterLayout) as build:
            element.setForegroundColor('#ff0000')
            self.assertIsNone(element.image)
            red = element.getImage()
            self.assertNotEqual(original.tobytes(), red.tobytes())
            element.setBackgroundColor('#0000ff')
            blue = element.getImage()
            self.assertEqual(blue.getpixel((0, 0)), (0, 0, 255))
            colors = blue.getcolors(blue.width * blue.height)
            self.assertIn((255, 0, 0), {color for _, color in colors})
            self.assertIs(element._letterLayout, layout)
            build.assert_not_called()
            element.setAdjYText(1)
            element.getImage()
            build.assert_called_once_with(80, 40)

    def test_scroll_colors_still_invalidate_rendered_image(self):
        element = TextDisplayElement(data='A', wordsPerLine=False)
        for setter in (element.setForegroundColor, element.setBackgroundColor):
            element.image = object()
            setter('#123456')
            self.assertIsNone(element.image)
