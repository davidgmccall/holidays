import io
import json
import unittest
from types import SimpleNamespace
from element.text_display import TextDisplayElement
from PIL import Image

class WordDropTests(unittest.TestCase):
    def make_element(self, **kwargs):
        return TextDisplayElement(data='Happy Holidays', wordsPerLine=True, **kwargs)

    def test_layout_and_letter_animation(self):
        e = self.make_element()
        image = e._renderWordDrop(160, 80)
        self.assertEqual(image.size, (160, 80))
        self.assertEqual(len(e._letterLayout), len('HappyHolidays'))
        self.assertEqual(image.getpixel((0, 0)), e.backgroundColor)
        e.dropFrame = 200
        finished = e._renderWordDrop(160, 80)
        self.assertNotEqual(finished.tobytes(), image.tobytes())

    def test_completion_advances_after_letters_land(self):
        e = self.make_element()
        d = SimpleNamespace(width=160, height=80, getPrevImage=lambda: None,
                            getBackgroundColor=lambda: '#000000')
        self.assertIsNotNone(e.display(d))
        for _ in range(100):
            e.stepAnimationForward()
        self.assertIsNone(e.display(d))

    def test_legacy_pickle_defaults_to_scroll(self):
        e = self.make_element()
        state = e.__getstate__()
        other = TextDisplayElement.__new__(TextDisplayElement)
        other.__setstate__(state[:10])
        self.assertFalse(other.wordsPerLine)

    def test_json_round_trip_flag(self):
        e = self.make_element()
        out = io.BytesIO()
        e.dumpJson(out)
        self.assertIs(json.loads(out.getvalue())['wordsPerLine'], True)

    def test_toggle_resets_animation(self):
        e = self.make_element()
        e.dropFrame = 25
        e.setWordsPerLine(False)
        self.assertFalse(e.wordsPerLine)
        self.assertEqual(e.dropFrame, 0)
        self.assertIsNone(e._letterLayout)



class FullScreenLetterTests(unittest.TestCase):
    def test_first_frame_fills_display(self):
        mask = Image.new('L', (8, 12), 255)
        scaled, x, y = TextDisplayElement._fallingLetter(mask, 20, 40, 0, 128, 64, Image.Resampling.NEAREST)
        self.assertEqual(scaled.size, (128, 64))
        self.assertEqual((x, y), (0, 0))

    def test_character_shrinks_and_moves_to_destination(self):
        mask = Image.new('L', (8, 12), 255)
        first = TextDisplayElement._fallingLetter(mask, 20, 40, 0, 128, 64, Image.Resampling.NEAREST)
        middle = TextDisplayElement._fallingLetter(mask, 20, 40, 6, 128, 64, Image.Resampling.NEAREST)
        final = TextDisplayElement._fallingLetter(mask, 20, 40, 12, 128, 64, Image.Resampling.NEAREST)
        self.assertGreater(first[0].width, middle[0].width)
        self.assertGreater(middle[0].width, final[0].width)
        self.assertLess(first[1], middle[1])
        self.assertLess(middle[1], final[1])
        self.assertLess(first[2], middle[2])
        self.assertLess(middle[2], final[2])
        self.assertIs(final[0], mask)
        self.assertEqual(final[1:], (20, 40))

    def test_completed_letters_use_exact_final_mask(self):
        mask = Image.new('L', (6, 9), 255)
        for elapsed in (12, 25, 100):
            self.assertEqual(TextDisplayElement._fallingLetter(mask, 3, 7, elapsed, 128, 64, Image.Resampling.NEAREST), (mask, 3, 7))

    def test_first_frame_visible_in_render(self):
        element = TextDisplayElement(data='A', wordsPerLine=True)
        element._letterLayout = [(Image.new('L', (8, 12), 255), 20, 40)]
        element._letterLayoutSize = (128, 64)
        frame = element._renderWordDrop(128, 64)
        self.assertEqual(frame.getpixel((0, 0)), element.foregroundColor)
        self.assertEqual(frame.getpixel((127, 63)), element.foregroundColor)

    def test_standard_mode_is_still_default(self):
        self.assertFalse(TextDisplayElement().wordsPerLine)


class WordDropVerticalFillTests(unittest.TestCase):
    def test_two_words_use_full_display_height(self):
        element = TextDisplayElement(data="Hi Ho", wordsPerLine=True)
        letters = element._buildLetterLayout(160, 80)
        self.assertEqual(len(letters), 4)
        self.assertLessEqual(min(y for mask, x, y in letters), 3)
        self.assertGreaterEqual(max(y + mask.height for mask, x, y in letters), 79)

    def test_long_word_still_fills_its_row_vertically(self):
        element = TextDisplayElement(data="WWWWWWWWWWWWWWWW", wordsPerLine=True)
        letters = element._buildLetterLayout(80, 48)
        self.assertGreaterEqual(max(mask.height for mask, x, y in letters), 47)
        self.assertLessEqual(max(x + mask.width for mask, x, y in letters), 80)

    def test_multiple_words_keep_order_and_separation(self):
        element = TextDisplayElement(data="One Two Three", wordsPerLine=True)
        letters = element._buildLetterLayout(200,  90)
        first, second, third = letters[:3], letters[3:6], letters[6:]
        self.assertLess(max(y for _, _, y in first), min(y for _, _, y in second))
        self.assertLess(max(y for _, _, y in second), min(y for _, _, y in third))


if __name__ == '__main__':
    unittest.main()
