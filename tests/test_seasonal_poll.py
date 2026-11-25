"""Exercise seasonal scheduling without network or system side effects."""
import unittest
from datetime import date, datetime, timezone, timedelta
from unittest.mock import Mock, patch
from controller_fixtures import scheduling_controller

from global_vars import Vars

class SeasonalPollTests(unittest.TestCase):
    def setUp(self):
        self.c = scheduling_controller()
        self.c.seasons = Mock(full_season_path='seasons.json')
        self.c.seasons.print.return_value = 'Holiday: /tmp/test.hol'
        self.c.seasons.get_file_name_and_actual.return_value = ('today.hol', None)
        self.c.syncer = None
        self.c.lastFileOpened = 'old.hol'
        self.c.openFile = Mock()
        self.now = datetime(2026, 11, 24, 12, tzinfo=timezone.utc)
        self.start = self.now - timedelta(hours=2)
        for target, kwargs in [('display.local_now', {}), ('display.os.path.getmtime', {'return_value': self.start.timestamp()-1}), ('display.os.execv', {}), ('seasonal_scheduler.call', {}), ('display.PUSHOVER_APP_TOKEN', {'new': ''}), ('display.messagebox.showerror', {}), ('seasonal_scheduler.print_exception', {})]:
            p = patch(target, **kwargs); value = p.start(); self.addCleanup(p.stop)
            setattr(self, target.split('.')[-1], value)
        p = patch.object(Vars, 'START_TIMESTAMP', self.start); p.start(); self.addCleanup(p.stop)
        # poll converts now to local time; freeze that conversion too.
        self.local_now.side_effect = lambda: self.now
        self.c.debugSunSetRise = self.now + timedelta(days=1)
    def test_noon_loads_synchronized_playlist(self):
        self.c.syncer = Mock(); self.c.syncer.filename.return_value = 'local.hol'
        actual = date(2026, 11, 26)
        self.c.seasons.get_file_name_and_actual.return_value = ("today.hol", actual)
        self.c.poll()
        self.c.syncer.filename.assert_called_once_with("today.hol")
        self.c.openFile.assert_called_once_with('local.hol', holActual=actual)
        self.execv.assert_not_called()
    def test_noon_unchanged_playlist(self):
        self.c.lastFileOpened = 'today.hol'
        self.c.poll(); self.c.openFile.assert_not_called()
    def test_restart_when_script_or_seasons_changes(self):
        self.now = self.now.replace(hour=13)
        self.getmtime.side_effect = [self.start.timestamp()+1, self.start.timestamp()-1]
        self.c.poll(); self.execv.assert_called_once()
        self.execv.reset_mock()
        self.getmtime.side_effect = [self.start.timestamp()-1, self.start.timestamp()+1]
        self.c.poll(); self.execv.assert_called_once()
    def test_restart_failure_reports_error(self):
        self.now = self.now.replace(hour=13)
        self.getmtime.side_effect = OSError('missing file')
        self.c.poll(); self.showerror.assert_called_once(); self.execv.assert_not_called()
    def test_weather_refresh_and_sunset_activation(self):
        self.c.seasons = None
        self.c.lastSunSetRiseGet = None
        self.c.autoSunSetRise = False
        self.c._weather_refresh = Mock()
        self.c._weather_refresh.poll.return_value = (self.now.replace(hour=6), self.now.replace(hour=18))
        self.c.poll(); self.c._weather_refresh.poll.assert_called_once()
        self.c._weather_refresh.poll.return_value = None
        self.assertIsNotNone(self.c.lastSunSetRiseGet)
        self.assertEqual(self.c.sunriseMinute, 0)
        self.assertEqual(self.c.sunsetMinute, 0)
        self.c.seasons = Mock(full_season_path='seasons.json')
        self.c.seasons.print.return_value = 'Holiday'
        self.now = self.now.replace(hour=23)
        self.c.autoSunSetRise = True
        self.c.sunsetHour = 18
        self.c.poll(); self.assertTrue(self.c.animate)

    def test_weather_uses_monotonic_clock_despite_wall_clock_changes(self):
        self.c.seasons = None
        self.c.autoSunSetRise = False
        self.c.lastSunSetRiseGet = None
        self.c._weather_refresh = Mock()
        self.c._weather_refresh.poll.side_effect = [
            (self.now.replace(hour=6), self.now.replace(hour=18)), None, None]
        with patch('display.time.monotonic', side_effect=[100, 101, 102]), \
             patch('display.time.time', side_effect=[1000000, 1, 2000000]):
            self.c.poll()
            self.assertEqual(self.c.lastSunSetRiseGet, 100)
            self.c.poll()
            self.c.poll()
        self.assertEqual([c.args for c in self.c._weather_refresh.poll.call_args_list],
                         [(100, None), (101, 100), (102, 100)])

    def test_offset_change_requests_weather_refresh(self):
        self.c.seasons = None
        self.c.autoSunSetRise = False
        self.c.lastSunSetRiseGet = 100
        self.c._weather_refresh = Mock()
        self.c._weather_refresh.poll.return_value = None
        with patch('display.time.monotonic', side_effect=[101, 102, 103]):
            self.c.poll()
            self.now = self.now.astimezone(timezone(timedelta(hours=-7)))
            self.c.poll()
            self.c.poll()
        self.assertEqual([c.args for c in self.c._weather_refresh.poll.call_args_list],
                         [(101, 100), (102, None), (103, None)])

    @patch('display.fallback_sun_times')
    def test_daily_fallback_and_openweather_recovery(self, fallback):
        self.c.seasons = None
        self.c.autoSunSetRise = False
        self.c.lastSunSetRiseGet = None
        self.c._weather_refresh = Mock()
        self.c._weather_refresh.poll.return_value = None
        fallback.return_value = (self.now.replace(hour=7), self.now.replace(hour=17))
        self.c.poll()
        self.assertEqual((self.c.sunriseHour, self.c.sunsetHour), (7, 17))
        self.assertIsNone(self.c.lastSunSetRiseGet)
        self.c.poll()
        fallback.assert_called_once()
        self.c._weather_refresh.poll.return_value = (self.now.replace(hour=8), self.now.replace(hour=16))
        self.c.poll()
        self.assertEqual((self.c.sunriseHour, self.c.sunsetHour), (8, 16))
        self.assertIsNotNone(self.c.lastSunSetRiseGet)
        self.now += timedelta(days=1)
        self.c._weather_refresh.poll.return_value = None
        self.c.poll()
        self.assertEqual(fallback.call_count, 2)
        self.assertIsNone(self.c.lastSunSetRiseGet)
        self.assertEqual((self.c.sunriseHour, self.c.sunsetHour), (7, 17))

    @patch('display.fallback_sun_times')
    def test_solar_console_output(self, fallback):
        self.c.seasons = None
        self.c.autoSunSetRise = True
        self.c.lastSunSetRiseGet = None
        self.c._weather_refresh = Mock()
        self.c._weather_refresh.poll.return_value = None
        fallback.return_value = (self.now.replace(hour=7), self.now.replace(hour=17))
        with patch('builtins.print') as output:
            self.c.poll()
            self.c.poll()
            output.assert_any_call('Sunrise/Sunset: Astral; Sunrise=07:00 Sunset=17:00', flush=True)
            output.assert_any_call('Auto animation: OFF; next automatic start: 17:00', flush=True)
            self.assertEqual(output.call_count, 2)
            self.c._weather_refresh.poll.return_value = (self.now.replace(hour=8), self.now.replace(hour=16))
            self.c.poll()
            output.assert_any_call('Sunrise/Sunset: OpenWeather; Sunrise=08:00 Sunset=16:00', flush=True)

    @patch('display.fallback_sun_times', return_value=None)
    def test_failed_astral_retains_solar_values(self, fallback):
        self.c.sunriseHour, self.c.sunriseMinute = 6, 55
        self.c.sunsetHour, self.c.sunsetMinute = 16, 38
        self.c._sun_source = 'OpenWeather'
        self.c._astral_key = None
        with patch('builtins.print') as output:
            self.c._refreshLocalSunTimes(self.now)
            self.c._refreshLocalSunTimes(self.now)
        fallback.assert_called_once_with(self.now)
        output.assert_called_once_with(
            'Sunrise/Sunset: OpenWeather (retained); Sunrise=06:55 Sunset=16:38',
            flush=True)
        self.assertEqual((self.c.sunriseHour, self.c.sunriseMinute,
                          self.c.sunsetHour, self.c.sunsetMinute), (6, 55, 16, 38))
        self.assertEqual(self.c._sun_source, 'OpenWeather')
