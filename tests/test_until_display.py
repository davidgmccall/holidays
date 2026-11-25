"""Regression tests for countdown logic and .hol serialization."""
import io
import json
import unittest
from datetime import date, datetime
from unittest.mock import patch

from element.until_display import UntilDisplayElement
from global_vars import Vars
from load_hol_json.load_hol_json import parse_until_date


class UntilDisplayTests(unittest.TestCase):
    def make_element(self, month=12, day=25, name='Christmas'):
        return UntilDisplayElement(data=datetime(2024, month, day), holidayName=name)

    def test_countdown_dates(self):
        element = self.make_element()
        self.assertEqual(element.getDaysUntil(date(2026, 12, 25)), 0)
        self.assertEqual(element.getDaysUntil(date(2026, 12, 24)), 1)
        self.assertEqual(element.getDaysUntil(date(2026, 12, 26)), 364)

    def test_leap_day(self):
        element = self.make_element(2, 29)
        self.assertEqual(element.getDaysUntil(date(2025, 3, 1)), (date(2028, 2, 29) - date(2025, 3, 1)).days)

    def test_text(self):
        element = self.make_element()
        with patch.object(element, 'getDaysUntil', return_value=25):
            self.assertEqual(element.getCountdownText(), '25 days until Christmas')
        with patch.object(element, 'getDaysUntil', return_value=0):
            self.assertEqual(element.getCountdownText(), 'Today is Christmas')

    def test_singular_day_text_and_render(self):
        element = self.make_element()
        with patch.object(element, 'getDaysUntil', return_value=1):
            self.assertEqual(element.getCountdownText(), '1 day until Christmas')
        with patch.object(element, 'getDaysUntil', return_value=2):
            self.assertEqual(element.getCountdownText(), '2 days until Christmas')
        from PIL import ImageDraw
        labels = []
        original_text = ImageDraw.ImageDraw.text
        def record_text(drawer, xy, text, *args, **kwargs):
            labels.append(text)
            return original_text(drawer, xy, text, *args, **kwargs)
        with patch.object(element, 'getDaysUntil', return_value=1):
            with patch.object(ImageDraw.ImageDraw, 'text', record_text):
                element._renderCountdownImage(128, 64)
        self.assertIn('1 Day', labels)
        self.assertNotIn('1 Days', labels)

    def test_json_escaping_and_legacy_bool(self):
        element = self.make_element(name='Holiday "special" \\ day\nnext')
        element.antiAliasing = True
        output = io.BytesIO()
        element.dumpJson(output)
        data = json.loads(output.getvalue())
        self.assertEqual(data['holidayName'], element.holidayName)
        self.assertEqual(data['antiAliasing'], 'true')
        self.assertEqual(data['transIn'], None)
        self.assertEqual(data['transOut'], None)
        self.assertEqual(data['date'], '12/25')

    def test_leap_day_serialization(self):
        output = io.BytesIO()
        self.make_element(2, 29).dumpJson(output)
        self.assertEqual(json.loads(output.getvalue())["date"], "02/29")

    def test_load_month_day_and_legacy_iso(self):
        self.assertEqual((parse_until_date("02/29").month, parse_until_date("02/29").day), (2, 29))
        self.assertEqual(parse_until_date("2024-12-25T00:00:00").day, 25)

    def test_render_size_and_spacing(self):
        element = self.make_element()
        with patch.object(element, 'getDaysUntil', return_value=25):
            image = element._renderCountdownImage(240, 360)
        self.assertEqual(image.size, (240, 360))
        self.assertEqual(element.UNTIL_HEIGHT_RATIO, .60)
        self.assertEqual(element.LINE_SPACING_RATIO, .03)

    def test_empty_holiday_name_renders_without_ink(self):
        element = self.make_element(name='')
        element.holidayName = ''
        with patch.object(element, 'getDaysUntil', return_value=0):
            image, mask = element._renderCountdownImage(128, 160, return_mask=True)
        self.assertEqual(image.size, (128, 160))
        self.assertIsNotNone(mask.crop((0, 0, 128, 80)).getbbox())
        self.assertIsNone(mask.crop((0, 90, 128, 160)).getbbox())

    def test_string_bool_compatibility(self):
        self.assertFalse(UntilDisplayElement(antiAliasing='false').antiAliasing)
        self.assertTrue(UntilDisplayElement(antiAliasing='true').antiAliasing)


if __name__ == '__main__':
    unittest.main()
