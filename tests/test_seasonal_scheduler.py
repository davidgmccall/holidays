"""Seasonal policy tests with no real system or notification side effects."""
import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch
import controller_fixtures  # initialize optional dependency shim
from global_vars import Vars
from seasonal_scheduler import should_animate, maintain_season, update_animation


class SchedulerTests(unittest.TestCase):
    def test_missing_pushover_preserves_maintenance(self):
        now = datetime(2026, 1, 20, Vars.REBOOT_HOUR, tzinfo=timezone.utc)
        c = SimpleNamespace(seasons=Mock(), autoSunSetRise=True, animate=False,
                            sunriseHour=6, sunriseMinute=0, sunsetHour=18, sunsetMinute=0,
                            setAnimation=Mock(), syncer=None, lastFileOpened='old.hol', openFile=Mock())
        c.seasons.get_file_name_and_actual.return_value = ('new.hol', None)
        c.seasons.print.return_value = 'Holiday'
        with patch('push_notifications.import_module', side_effect=ImportError), \
             patch.object(Vars, 'PUSHOVER_ENABLED', True), \
             patch.object(Vars, 'START_TIMESTAMP', now - timedelta(days=Vars.REBOOT_DAYS)), \
             patch('seasonal_scheduler.os.uname', return_value=SimpleNamespace(release='rpi', version='Debian', machine='aarch64')), \
             patch('seasonal_scheduler.call') as reboot, \
             patch('seasonal_scheduler.os.path.getmtime', return_value=now.timestamp()), \
             patch('seasonal_scheduler.os.execv') as restart:
            maintain_season(c, now, 'token', Mock())
            reboot.assert_called_once_with(['/usr/bin/sudo', '/usr/sbin/reboot'])
            maintain_season(c, now.replace(hour=12), 'token', Mock())
            c.openFile.assert_called_once_with('new.hol', holActual=None)
            maintain_season(c, now.replace(hour=13), 'token', Mock())
            self.assertEqual(restart.call_count, 2)
            update_animation(c, now.replace(hour=19), 'token')
            c.setAnimation.assert_called_once_with(True)

    def test_backend_exit_preserves_animation(self):
        c = SimpleNamespace(autoSunSetRise=True, animate=False, seasons=None,
                            sunriseHour=6, sunriseMinute=0, sunsetHour=18, sunsetMinute=0,
                            setAnimation=Mock())
        backend = Mock()
        backend.pushMessage.side_effect = SystemExit(255)
        with patch.object(Vars, "PUSHOVER_ENABLED", True), patch("push_notifications.import_module", return_value=backend):
            update_animation(c, datetime(2026, 1, 1, 19), "test-token")
        c.setAnimation.assert_called_once_with(True)

    def test_sun_boundaries(self):
        for hour, minute, expected in [(6, 29, True), (6, 30, True), (6, 31, False), (18, 14, False), (18, 15, True), (23, 0, True)]:
            with self.subTest(hour=hour, minute=minute):
                self.assertEqual(should_animate(datetime(2026, 1, 1, hour, minute), (6, 30), (18, 15)), expected)

    def test_activation_without_seasons(self):
        c = SimpleNamespace(autoSunSetRise=True, animate=False, seasons=None,
                            sunriseHour=6, sunriseMinute=0, sunsetHour=18, sunsetMinute=0,
                            setAnimation=Mock())
        with patch('seasonal_scheduler.push_message', create=True) as notify:
            update_animation(c, datetime(2026, 1, 1, 19), 'test-token')
        c.setAnimation.assert_called_once_with(True)
        notify.assert_called_once()

    def test_reboot_hardware_guard(self):
        now = datetime(2026, 1, 20, Vars.REBOOT_HOUR, tzinfo=timezone.utc)
        c = SimpleNamespace(seasons=Mock())
        with patch.object(Vars, 'START_TIMESTAMP', now - timedelta(days=Vars.REBOOT_DAYS)), \
             patch('seasonal_scheduler.os.uname', return_value=SimpleNamespace(release='rpi', version='Debian', machine='aarch64')), \
             patch('seasonal_scheduler.call') as reboot, \
             patch('seasonal_scheduler.push_message', create=True) as notify:
            maintain_season(c, now, 'test-token', Mock())
            reboot.assert_called_once_with(['/usr/bin/sudo', '/usr/sbin/reboot'])
            notify.assert_called_once()
            reboot.reset_mock()
            maintain_season(c, now, '', Mock())
            reboot.assert_called_once_with(['/usr/bin/sudo', '/usr/sbin/reboot'])
            reboot.reset_mock()
            with patch('seasonal_scheduler.os.uname', return_value=SimpleNamespace(release='generic', version='Debian', machine='aarch64')):
                maintain_season(c, now, '', Mock())
            reboot.assert_not_called()

    def test_disabled_notifications_preserve_maintenance(self):
        now = datetime(2026, 1, 20, Vars.REBOOT_HOUR, tzinfo=timezone.utc)
        c = SimpleNamespace(seasons=Mock(), autoSunSetRise=True, animate=False,
                            sunriseHour=6, sunriseMinute=0, sunsetHour=18, sunsetMinute=0,
                            setAnimation=Mock(), syncer=None, lastFileOpened='old.hol', openFile=Mock())
        c.seasons.get_file_name_and_actual.return_value = ('new.hol', None)
        c.seasons.print.return_value = 'Holiday'
        with patch.object(Vars, 'PUSHOVER_ENABLED', False), \
             patch.object(Vars, 'START_TIMESTAMP', now - timedelta(days=Vars.REBOOT_DAYS)), \
             patch('seasonal_scheduler.os.uname', return_value=SimpleNamespace(release='rpi', version='Debian', machine='aarch64')), \
             patch('seasonal_scheduler.call') as reboot, \
             patch('seasonal_scheduler.os.path.getmtime', return_value=now.timestamp()), \
             patch('seasonal_scheduler.os.execv') as restart, \
             patch('seasonal_scheduler.push_message', create=True) as notify:
            maintain_season(c, now, 'token', Mock())
            reboot.assert_called_once_with(['/usr/bin/sudo', '/usr/sbin/reboot'])
            maintain_season(c, now.replace(hour=12), 'token', Mock())
            c.openFile.assert_called_once_with('new.hol', holActual=None)
            maintain_season(c, now.replace(hour=13), 'token', Mock())
            self.assertTrue(restart.called)
            update_animation(c, now.replace(hour=19), 'token')
            c.setAnimation.assert_called_once_with(True)
            notify.assert_not_called()


class SeasonalRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 20, 13, tzinfo=timezone.utc)
        self.controller = SimpleNamespace(seasons=Mock(), syncer=None,
                                          lastFileOpened='old.hol', openFile=Mock())
        self.controller.seasons.full_season_path = 'seasons.json'
        self.controller.seasons.print.return_value = 'Holiday'
        for name, value in [('START_TIMESTAMP', self.now - timedelta(hours=1)),
                            ('PUSHOVER_ENABLED', True)]:
            p = patch.object(Vars, name, value)
            p.start(); self.addCleanup(p.stop)
        for name in ('call', 'os.execv', 'push_message', 'print_exception', 'os.path.getmtime'):
            p = patch('seasonal_scheduler.' + name, create=True)
            setattr(self, name.split('.')[-1], p.start()); self.addCleanup(p.stop)

    def test_restart_failure_recovery(self):
        self.getmtime.side_effect = OSError('missing script')
        dialog = Mock()
        maintain_season(self.controller, self.now, 'token', dialog)
        dialog.assert_called_once_with('Error', 'Restarting\nmissing script')
        self.call.assert_not_called()
        dialog.side_effect = RuntimeError('display unavailable')
        maintain_season(self.controller, self.now, 'token', dialog)
        self.call.assert_called_once_with(['/usr/bin/sudo', '/usr/sbin/reboot'])
        self.call.side_effect = OSError('reboot failed')
        with self.assertRaises(SystemExit) as exc:
            maintain_season(self.controller, self.now, 'token', dialog)
        self.assertEqual(exc.exception.code, 255)
        self.execv.assert_not_called()

    def test_scheduled_reboot_failure(self):
        now = self.now.replace(hour=Vars.REBOOT_HOUR)
        self.call.side_effect = OSError('reboot failed')
        with patch.object(Vars, 'START_TIMESTAMP', now - timedelta(days=Vars.REBOOT_DAYS)), \
             patch('seasonal_scheduler.os.uname', return_value=SimpleNamespace(release='rpi', version='Debian', machine='aarch64')):
            with self.assertRaises(SystemExit) as exc:
                maintain_season(self.controller, now, 'token', Mock())
        self.assertEqual(exc.exception.code, 255)
        self.push_message.assert_called_once()
        self.call.assert_called_once_with(['/usr/bin/sudo', '/usr/sbin/reboot'])

    def test_restart_notifications(self):
        old = Vars.START_TIMESTAMP.timestamp() - 1
        new = self.now.timestamp()
        for times, reason in [([new, old], 'script has changed'), ([old, new], 'season.json has changed')]:
            with self.subTest(reason=reason):
                self.getmtime.side_effect = times
                self.push_message.reset_mock(); self.execv.reset_mock()
                maintain_season(self.controller, self.now, 'token', Mock())
                self.execv.assert_called_once()
                self.push_message.assert_called_once()
                self.assertIn(reason, self.push_message.call_args.args[0])
        self.call.assert_not_called()

    def test_noon_sync_and_unchanged_playlist(self):
        c = self.controller
        c.syncer = Mock(); c.syncer.filename.return_value = 'local.hol'
        actual = self.now.date()
        c.seasons.get_file_name_and_actual.return_value = ('remote.hol', actual)
        self.getmtime.return_value = Vars.START_TIMESTAMP.timestamp() - 1
        noon = self.now.replace(hour=12)
        maintain_season(c, noon, 'token', Mock())
        c.openFile.assert_called_once_with('local.hol', holActual=actual)
        self.push_message.assert_called_once()
        c.lastFileOpened = 'local.hol'; c.openFile.reset_mock(); self.push_message.reset_mock()
        maintain_season(c, noon, 'token', Mock())
        c.openFile.assert_not_called(); self.push_message.assert_not_called()
        self.getmtime.return_value = self.now.timestamp()
        maintain_season(c, noon, '', Mock())
        c.openFile.assert_called_once_with('local.hol', holActual=actual)
        self.push_message.assert_not_called()

    def test_no_seasons(self):
        self.controller.seasons = None
        maintain_season(self.controller, self.now, 'token', Mock())
        self.getmtime.assert_not_called(); self.call.assert_not_called(); self.execv.assert_not_called()
