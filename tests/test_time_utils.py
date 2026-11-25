import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, Mock
from time_utils import utc_now, local_now, utc_from_timestamp
from global_vars import Vars
from seasonal_scheduler import holiday_summary


class TimestampTests(unittest.TestCase):
    def test_utc_instants(self):
        self.assertIs(utc_now().tzinfo, timezone.utc)
        self.assertIs(Vars.START_TIMESTAMP.tzinfo, timezone.utc)
        self.assertEqual(utc_from_timestamp(0), datetime(1970, 1, 1, tzinfo=timezone.utc))

    def test_local_conversion_preserves_instant(self):
        for instant in (datetime(2026, 3, 8, 9, tzinfo=timezone.utc),
                        datetime(2026, 11, 1, 8, tzinfo=timezone.utc)):
            with patch('time_utils.utc_now', return_value=instant):
                self.assertEqual(local_now(), instant)
                self.assertIsNotNone(local_now().utcoffset())

    def test_calendar_boundary_preserves_wall_time(self):
        now = datetime(2026, 11, 24, 23, tzinfo=timezone(timedelta(hours=-7)))
        seasons = Mock()
        seasons.print.return_value = 'Holiday'
        holiday_summary(seasons, now)
        seasons.print.assert_called_once_with(start=datetime(2026, 11, 24).date(), num=5)
