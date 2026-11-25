"""Headless behavioral coverage of both text animation modes."""
import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
from element.text_display import TextDisplayElement
from global_vars import Vars


class TextAnimationCoverageTests(unittest.TestCase):
    def display_stub(self, width=160, height=64):
        return SimpleNamespace(width=width, height=height, numPixelsX=width,
                               getPrevImage=lambda: Image.new('RGB', (width, height)),
                               getBackgroundColor=lambda: '#000000')

    def test_scroll_renders_then_advances_to_completion(self):
        element = TextDisplayElement(data='Coverage scroll animation', wordsPerLine=False)
        screen = self.display_stub()
        self.assertEqual(element.display(screen).size, (screen.width * 3, screen.height))
        self.assertGreater(element.textWidth, 0)
        initial = element.offsetX
        element.stepAnimationForward()
        self.assertNotEqual(element.offsetX, initial)
        element.offsetX = element.textWidth + 1
        self.assertIsNone(element.display(screen))

    def test_scroll_zero_width_and_backward(self):
        element = TextDisplayElement(data='I')
        screen = self.display_stub()
        self.assertIsNotNone(element.display(screen))
        self.assertEqual(element.textWidth, 0)
        element.stepAnimationForward()
        element.stepAnimationBackward()
        self.assertIsNotNone(element.display(screen))

    def test_scroll_anti_alias_and_adjustments_invalidate(self):
        element = TextDisplayElement(data='Hello', antiAliasing=True)
        screen = self.display_stub()
        element.display(screen)
        self.assertIsNotNone(element.font)
        element.setAdjYText(2)
        self.assertIsNone(element.image)
        element.display(screen)
        element.setAdjHeightText(3)
        self.assertIsNone(element.font)
        element.display(screen)
        element.setAntiAliasing(False)
        self.assertIsNone(element.image)
        element.display(screen)
        element.setForegroundColor('#FF0000')
        element.setBackgroundColor('#001100')
        self.assertEqual(element.foregroundColor, (255, 0, 0))
        self.assertEqual(element.backgroundColor, (0, 17, 0))
        element.setFontPath(Vars.fonts[0])
        self.assertIsNone(element.font)
        element.setText('New words')
        self.assertEqual(element.offsetX, 0)
        self.assertEqual(element.padText, '         ')

    def test_drop_layout_empty_single_and_multiline(self):
        element = TextDisplayElement(data='   ', wordsPerLine=True)
        self.assertEqual(element._buildLetterLayout(80, 32), [])
        self.assertEqual(element._renderWordDrop(80, 32).size, (80, 32))
        element.setText('One')
        self.assertEqual(len(element._buildLetterLayout(80, 32)), 3)
        element.setText('Two separate words')
        layout = element._buildLetterLayout(80, 60)
        self.assertEqual(len(layout), len('Twoseparatewords'))
        self.assertTrue(all(mask.width > 0 and mask.height > 0 for mask, _, _ in layout))

    def test_drop_rebuilds_when_display_size_changes(self):
        element = TextDisplayElement(data='Two words', wordsPerLine=True, antiAliasing=True)
        element._renderWordDrop(80, 40)
        self.assertEqual(element._letterLayoutSize, (80, 40))
        element._renderWordDrop(120, 60)
        self.assertEqual(element._letterLayoutSize, (120, 60))
        element.dropFrame = 200
        self.assertEqual(element._renderWordDrop(120, 60).size, (120, 60))

    def test_full_screen_glyph_shrinks_to_exact_destination(self):
        element = TextDisplayElement(data='A', wordsPerLine=True)
        mask, x, y = element._buildLetterLayout(100, 50)[0]
        resample = Image.Resampling.NEAREST
        first, left, top = element._fallingLetter(mask, x, y, 0, 100, 50, resample)
        self.assertEqual((first.size, left, top), ((100, 50), 0, 0))
        middle, _, _ = element._fallingLetter(mask, x, y, 6, 100, 50, resample)
        self.assertLessEqual(middle.width, 100)
        last, left, top = element._fallingLetter(mask, x, y, 12, 100, 50, resample)
        self.assertIs(last, mask)
        self.assertEqual((left, top), (x, y))

    def test_drop_forward_backward_and_reset(self):
        element = TextDisplayElement(data='A', wordsPerLine=True)
        screen = self.display_stub()
        element.display(screen)
        element.stepAnimationForward()
        self.assertEqual(element.dropFrame, 1)
        element.stepAnimationBackward()
        self.assertEqual(element.dropFrame, 0)
        for _ in range(20):
            element.stepAnimationForward()
        self.assertTrue(element.wordDropDone)
        self.assertIsNone(element.display(screen))
        element.stepAnimationBackward()
        self.assertFalse(element.wordDropDone)
        element.reset()
        self.assertEqual(element.dropFrame, 0)
        self.assertFalse(element.wordDropDone)

    def test_pickle_round_trip_preserves_drop_mode_and_colors(self):
        element = TextDisplayElement(data='A B', wordsPerLine=True,
                                     foregroundColor='#123456', backgroundColor='#654321')
        state = element.__getstate__()
        restored = TextDisplayElement.__new__(TextDisplayElement)
        restored.__setstate__(state)
        self.assertTrue(restored.wordsPerLine)
        self.assertEqual(restored.foregroundColor, (18, 52, 86))
        self.assertEqual(restored.backgroundColor, (101, 67, 33))
        self.assertEqual(restored.dropFrame, 0)
        output = io.BytesIO()
        restored.dumpJson(output)
        self.assertTrue(json.loads(output.getvalue())['wordsPerLine'])

    def test_preview_generation_without_tk(self):
        for drop in (True, False):
            element = TextDisplayElement(data='Preview text', wordsPerLine=drop)
            with patch.object(element, '_setButtonPreview') as preview:
                element.setButtonImage('160', 64)
                self.assertEqual(preview.call_args.args[0].size, (80, 64))


if __name__ == '__main__':
    unittest.main()
