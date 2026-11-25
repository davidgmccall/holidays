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

    def test_astral_adapter_and_fallback(self):
        import sys
        from unittest.mock import Mock
        from datetime import timezone
        local = datetime(2026, 11, 24, 12, tzinfo=timezone.utc)
        astral, sun = Mock(), Mock()
        sun.sunrise.return_value = local.replace(hour=6)
        sun.sunset.return_value = local.replace(hour=18)
        with patch.dict(sys.modules, {'astral': astral, 'astral.sun': sun}), \
             patch.dict('os.environ', {'WEATHER_LATITUDE': '1', 'WEATHER_LONGITUDE': '2'}):
            result = weather.fallback_sun_times(local)
        self.assertEqual(result, (sun.sunrise.return_value.astimezone(), sun.sunset.return_value.astimezone()))
        astral.Observer.assert_called_once_with(latitude=1, longitude=2)
        self.assertEqual(sun.sunrise.call_args.kwargs['date'], local.date())

    @patch('weather.calculate_sun_times', side_effect=ValueError('no solar event'))
    def test_astral_failure(self, calculate):
        with self.assertLogs(level='WARNING'):
            self.assertIsNone(weather.fallback_sun_times(datetime.now()))

    @patch.dict('os.environ', {'OPENWEATHER_API_KEY': ''})
    def test_failure_console_message_is_not_repeated(self):
        r = weather.WeatherRefresh()
        with patch('builtins.print') as output:
            r.poll(100, None)
            r.poll(400, None)
        output.assert_called_once_with('OpenWeather: API key not defined (OPENWEATHER_API_KEY); using local fallback or retained sun times', flush=True)

    def test_safe_failure_reasons(self):
        from requests import Response, exceptions as e
        for status, expected in [(401, 'HTTP 401'), (403, 'HTTP 403'), (429, 'HTTP 429'), (503, 'HTTP 503')]:
            response = Response()
            response.status_code = status
            self.assertIn(expected, weather.failure_reason(e.HTTPError('secret', response=response)))
        cases = [(e.HTTPError('secret'), 'HTTP request failed'),
                 (e.Timeout('secret'), 'Connection timed out'),
                 (e.ConnectionError('secret'), 'Connection failed'),
                 (e.JSONDecodeError('secret', '', 0), 'Invalid response data'),
                 (e.RequestException('secret'), 'Request failed'),
                 (ValueError('secret'), 'Invalid response data'),
                 (RuntimeError('secret'), 'Unexpected refresh failure')]
        for error, expected in cases:
            with self.subTest(error=type(error)):
                reason = weather.failure_reason(error)
                self.assertIn(expected, reason)
                self.assertNotIn('secret', reason)

    def test_changed_failure_and_recovery(self):
        r = weather.WeatherRefresh()
        with patch('builtins.print') as output:
            r._report_failure('first')
            r._report_failure('first')
            r._report_failure('second')
            r.pending = True
            r.results.put((('rise', 'set'), None))
            self.assertEqual(r.poll(100, None), ('rise', 'set'))
            r._report_failure('second')
        self.assertEqual(output.call_count, 3)
