import unittest
from unittest.mock import patch
from datetime import datetime
import weather


class WeatherTests(unittest.TestCase):
    @patch.dict('os.environ', {'OPENWEATHER_API_KEY': 'test', 'WEATHER_LATITUDE': '1', 'WEATHER_LONGITUDE': '2'})
    @patch('weather.requests.get')
    def test_fetch(self, get):
        get.return_value.json.return_value = {'current': {'sunrise': 0, 'sunset': 3600}}
        self.assertEqual(weather.fetch_sun_times(), tuple(datetime.fromtimestamp(t).astimezone() for t in (0, 3600)))
        self.assertEqual(get.call_args.kwargs['params']['lat'], 1)
        get.return_value.raise_for_status.assert_called_once()

    @patch.dict('os.environ', {'OPENWEATHER_API_KEY': 'test'})
    @patch('weather.Thread')
    @patch('weather.fetch_sun_times')
    def test_refresh(self, fetch, thread):
        r = weather.WeatherRefresh()
        self.assertIsNone(r.poll(100, None))
        self.assertIsNone(r.poll(101, None))
        thread.assert_called_once_with(target=r._worker, daemon=True)
        fetch.side_effect = ValueError('bad response')
        with self.assertLogs(level='WARNING'):
            r._worker()
        self.assertIsNone(r.poll(102, None))
        self.assertIsNone(r.poll(401, None))
        self.assertEqual(thread.call_count, 1)
        r.poll(402, None)
        fetch.side_effect = None
        fetch.return_value = ('rise', 'set')
        r._worker()
        self.assertEqual(r.poll(403, None), ('rise', 'set'))
        r.poll(404, 403)
        self.assertEqual(thread.call_count, 2)

    @patch.dict('os.environ', {'OPENWEATHER_API_KEY': ''})
    def test_missing_key(self):
        r = weather.WeatherRefresh()
        self.assertIsNone(r.poll(100, None))
        self.assertFalse(r.pending)
        self.assertEqual(r.retry_at, 400)

    @patch.dict('os.environ', {'OPENWEATHER_API_KEY': 'test'})
    @patch('weather.Thread')
    def test_start_failure(self, thread):
        thread.return_value.start.side_effect = RuntimeError()
        r = weather.WeatherRefresh()
        r.poll(100, None)
        self.assertFalse(r.pending)
        self.assertEqual(r.retry_at, 400)

    @patch.dict('os.environ', {'OPENWEATHER_API_KEY': 'test'})
    @patch('weather.Thread')
    def test_daily_refresh_boundary(self, thread):
        r = weather.WeatherRefresh()
        r.poll(100 + 86400, 100)
        thread.assert_not_called()
        r.poll(100 + 86401, 100)
        thread.assert_called_once()
