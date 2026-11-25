import copy
import unittest
from datetime import date, datetime, timezone, timedelta
from unittest.mock import patch

from element.until_display import UntilDisplayElement
from legacy_import import countdown_date
from time_utils import calendar_date


class CalendarDateTests(unittest.TestCase):
    def test_leap_day_edit(self):
        element = UntilDisplayElement(data=date(2025, 1, 1))
        element.setDate('2/29')
        self.assertEqual(element.data, date(2000, 2, 29))
        self.assertEqual(element.getDaysUntil(date(2027, 2, 28)), 366)
        with self.assertRaises(ValueError):
            element.setDate('2/30')
        self.assertEqual(element.data, date(2000, 2, 29))

    def test_legacy_datetime_and_snapshot(self):
        value = datetime(2024, 12, 25, 23, tzinfo=timezone(timedelta(hours=-7)))
        element = UntilDisplayElement(data=value)
        self.assertIs(type(element.data), date)
        self.assertEqual(element.data, date(2024, 12, 25))
        state = (value,) + element.__getstate__()[1:]
        element.__setstate__(state)
        self.assertEqual(copy.deepcopy(element).data, value.date())
        self.assertEqual(calendar_date(value.isoformat()), value.date())

    def test_legacy_import_and_default(self):
        self.assertEqual(countdown_date('12/25'), date(2000, 12, 25))
        self.assertEqual(countdown_date('invalid'), date.today())
        self.assertEqual(UntilDisplayElement().data, date.today())

    def test_calendar_days_across_dst(self):
        element = UntilDisplayElement(data='03/10')
        self.assertEqual(element.getDaysUntil(date(2025, 3, 8)), 2)
        element.setDate('11/03')
        self.assertEqual(element.getDaysUntil(date(2025, 11, 1)), 2)
