"""Headless scheduling and real source-monitor integration checks."""
from importlib import metadata
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from tkinter import TclError
import unittest
import sys
from unittest.mock import Mock, patch

from source_watch import RestartRequest, SourceWatch, editable_root


class SourceWatchTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        self.root = Mock()
        self.root.after.return_value = 'timer'
        self.now = 0
        self.discovery = patch('source_watch.editable_root', return_value=None)
        self.discovery.start()
        self.addCleanup(self.discovery.stop)
        self.watch = SourceWatch(self.root, self.project, clock=lambda: self.now)

    def write(self, name, text='original'):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def tick(self, now):
        self.now = now
        # Execute the actual registered callback, independent of playback.
        self.root.after.call_args.args[1]()

    def test_real_monitor_scope_and_settling(self):
        self.write('holiday_display.py')
        self.write('element/nested/old.py')
        with self.watch as watch:
            self.assertIs(watch, self.watch)
            self.root.after.assert_called_once_with(5000, self.watch.poll)
            for name in ('private.py', 'pushover_secrets.py', 'tests/test.py',
                         'config/seasons.json', 'element/cache.dat',
                         'element/__pycache__/ignored.py', 'global_vars/pushover_secrets.py'):
                self.write(name)
            with self.assertNoLogs(level='WARNING'):
                self.tick(5)
                self.tick(15)
            self.write('holiday_display.py', 'different length')
            self.write('element/nested/new.py')
            (self.project / 'element/nested/old.py').unlink()
            with self.assertNoLogs(level='WARNING'):
                self.tick(20)
                self.tick(25)
            with self.assertLogs(level='WARNING') as logs:
                self.tick(30)
            self.assertEqual(len(logs.output), 1)
            self.assertIn('element/nested/new.py, element/nested/old.py, holiday_display.py', logs.output[0])
            self.assertIn('observation only', logs.output[0])
            with self.assertNoLogs(level='WARNING'):
                self.tick(35)
        self.root.after_cancel.assert_called_once_with('timer')
        self.assertIsNone(self.watch.job)
        self.root.after.reset_mock()
        self.watch.poll()  # stale callback must not restart scheduling
        self.root.after.assert_not_called()

    def test_scan_error_retries(self):
        self.write('display.py')
        with self.watch:
            self.write('display.py', 'new content')
            self.tick(5)
            with patch.object(self.watch.monitor, '_snapshot', side_effect=PermissionError('unavailable')):
                with self.assertLogs(level='WARNING') as logs:
                    self.tick(10)
            self.assertIn('will retry', logs.output[0])
            self.root.after.assert_called_with(5000, self.watch.poll)
            with self.assertNoLogs(level='WARNING'):
                self.tick(15)
                self.tick(20)
            with self.assertLogs(level='WARNING') as logs:
                self.tick(25)
            self.assertIn('display.py', logs.output[0])

    def test_exit_on_exception_and_cancel_failure(self):
        self.root.after_cancel.side_effect = TclError('window gone')
        with self.assertLogs(level='WARNING') as logs:
            with self.assertRaisesRegex(RuntimeError, 'mainloop failed'):
                with self.watch:
                    raise RuntimeError('mainloop failed')
        self.assertIn('Unable to cancel', logs.output[0])
        self.assertFalse(self.watch.active)
        self.assertIsNone(self.watch.job)

    def test_exit_without_pending_job(self):
        self.root.after.return_value = None
        with self.watch:
            pass
        self.root.after_cancel.assert_not_called()

    def test_all_runtime_packages_and_root_modules_selected(self):
        # Exercise every selected package and root module using the public scope.
        from source_watch import PACKAGES, ROOT_FILES
        with self.watch:
            for name in ROOT_FILES:
                self.write(name)
            for name in PACKAGES:
                self.write(f'{name}/nested/module.py')
            self.tick(5)
            with self.assertLogs(level='WARNING') as logs:
                self.tick(15)
        for name in (*ROOT_FILES, *(f'{p}/nested/module.py' for p in PACKAGES)):
            self.assertIn(name, logs.output[0])


    def test_active_seasons_file_and_source_callback(self):
        self.write('calendar/seasons.json', '{}')
        changed = Mock()
        self.watch = SourceWatch(self.root, self.project, on_change=changed,
                                 season_path=self.project / 'calendar/seasons.json',
                                 clock=lambda: self.now)
        with self.watch:
            self.write('calendar/other.json')
            self.tick(5)
            self.write('calendar/seasons.json', '{"updated": {}}')
            self.write('display.py')
            self.tick(10)
            self.tick(15)
            changed.assert_not_called()
            with self.assertLogs(level='WARNING'):
                self.tick(20)
            changed.assert_called_once_with(('display.py', 'seasons: seasons.json'))
            self.tick(25)
            changed.assert_called_once()

    def test_source_callback_without_seasons(self):
        changed = Mock()
        self.watch.on_change = changed
        with self.watch:
            self.write('display.py')
            self.tick(5)
            with self.assertLogs(level='WARNING'):
                self.tick(15)
        changed.assert_called_once_with(('display.py',))

    def test_missing_seasons_file_does_not_restart_until_recreated(self):
        self.write('calendar/seasons.json', '{}')
        changed = Mock()
        season = self.project / 'calendar/seasons.json'
        self.watch = SourceWatch(self.root, self.project, on_change=changed,
                                 season_path=season, clock=lambda: self.now)
        with self.watch:
            season.unlink()
            self.tick(5)
            with self.assertLogs(level='WARNING') as logs:
                self.tick(15)
            self.assertIn('active seasons file unavailable', logs.output[0])
            changed.assert_not_called()
            self.write('calendar/seasons.json', '{"recreated": {}}')
            self.tick(20)
            with self.assertLogs(level='WARNING'):
                self.tick(30)
            changed.assert_called_once_with(('seasons: seasons.json',))
        with patch.object(Path, 'is_file', side_effect=PermissionError('denied')):
            self.assertFalse(self.watch._season_available())


    def configure_editable(self, callback):
        # Keep dependencies outside the application tree, as in a real install.
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        roots = {'dgm-pushover': base / 'pushover checkout',
                 'dgm-source-monitor': base / 'monitor checkout'}
        for root in roots.values():
            root.mkdir()
        with patch('source_watch.editable_root', side_effect=roots.get):
            self.watch = SourceWatch(self.root, self.project, on_change=callback,
                                     clock=lambda: self.now)
        return roots

    def test_cross_root_changes_settle_together_and_exclude_private_files(self):
        changed = Mock()
        roots = self.configure_editable(changed)
        push = roots['dgm-pushover']
        monitor = roots['dgm-source-monitor']
        (monitor / 'source_monitor').mkdir()
        (push / 'pushover.py').write_text('initial')
        (monitor / 'source_monitor/monitor.py').write_text('initial')
        with self.watch:
            self.write('display.py')
            self.tick(5)
            (push / 'pushover.py').write_text('updated = 123')
            self.tick(10)
            (monitor / 'source_monitor/monitor.py').write_text('updated = 123')
            self.tick(15)
            (push / 'pushover_secrets.py').write_text('fixture only')
            (push / 'unrelated.py').write_text('ignored')
            (monitor / 'outside.py').write_text('ignored')
            self.tick(20)
            changed.assert_not_called()
            with self.assertLogs(level='WARNING'):
                self.tick(25)
            changed.assert_called_once_with(('dgm-pushover: pushover.py',
                                             'dgm-source-monitor: source_monitor/monitor.py',
                                             'display.py'))
            self.tick(30)
            changed.assert_called_once()

    def test_failed_dependency_scan_blocks_restart_until_recovery(self):
        changed = Mock()
        self.configure_editable(changed)
        with self.watch:
            self.write('display.py')
            self.tick(5)
            dependency = self.watch.dependencies[0][1]
            with patch.object(dependency, '_snapshot', side_effect=OSError('offline')):
                with self.assertLogs(level='WARNING'):
                    self.tick(10)
                    self.tick(15)
            changed.assert_not_called()
            self.tick(20)
            self.tick(25)
            changed.assert_not_called()
            with self.assertLogs(level='WARNING'):
                self.tick(30)
            changed.assert_called_once_with(('display.py',))

    def test_observed_transient_change_conservatively_restarts(self):
        changed = Mock()
        self.watch.on_change = changed
        with self.watch:
            self.write('element/temporary.py')
            self.tick(5)
            (self.project / 'element/temporary.py').unlink()
            self.tick(10)
            self.tick(15)
            changed.assert_not_called()
            with self.assertLogs(level='WARNING'):
                self.tick(20)
            changed.assert_called_once_with(('element/temporary.py',))

    def test_invalid_python_retains_batch_until_fixed(self):
        changed = Mock()
        self.watch.on_change = changed
        with self.watch:
            self.write('display.py', 'def broken(:')
            self.write('element/new.py', 'raise RuntimeError("must not execute")')
            self.tick(5)
            with self.assertLogs(level='WARNING') as logs:
                self.tick(15)
                self.tick(25)
            self.assertIn('SyntaxError', logs.output[0])
            changed.assert_not_called()
            self.write('display.py', 'fixed = True')
            self.tick(30)
            self.tick(35)
            changed.assert_not_called()
            with self.assertLogs(level='WARNING'):
                self.tick(40)
            changed.assert_called_once_with(('display.py', 'element/new.py'))
        self.assertFalse((self.project / 'element/__pycache__').exists())

    def test_invalid_seasons_retains_source_batch(self):
        self.write('calendar/seasons.json', '{}')
        changed = Mock()
        self.watch = SourceWatch(self.root, self.project, on_change=changed,
                                 season_path=self.project / 'calendar/seasons.json',
                                 clock=lambda: self.now)
        with self.watch:
            self.write('calendar/seasons.json', '{invalid')
            self.write('display.py')
            self.tick(5)
            with self.assertLogs(level='WARNING'):
                self.tick(15)
            changed.assert_not_called()
            self.write('calendar/seasons.json', '[1, 2]')
            self.tick(20)
            with self.assertLogs(level='WARNING'):
                self.tick(30)
            changed.assert_not_called()
            self.write('calendar/seasons.json', '{"fixed": {}}')
            self.tick(35)
            with self.assertLogs(level='WARNING'):
                self.tick(45)
            changed.assert_called_once_with(('display.py', 'seasons: seasons.json'))

    def test_missing_required_source_and_nonregular_replacement(self):
        for name in ('holiday_display.py', 'element/__init__.py'):
            with self.subTest(name=name):
                self.watch.pending = {('', name)}
                with self.assertLogs(level='WARNING'):
                    self.assertFalse(self.watch._validate_changes())
        self.write('private.py', 'value = 1')
        (self.project / 'display.py').symlink_to(self.project / 'private.py')
        self.watch.pending = {('', 'display.py')}
        with self.assertLogs(level='WARNING'):
            self.assertFalse(self.watch._validate_changes())
        (self.project / 'element').mkdir()
        self.write('outside/module.py', 'value = 1')
        (self.project / 'element/nested').symlink_to(self.project / 'outside', target_is_directory=True)
        self.watch.pending = {('', 'element/nested/module.py')}
        with self.assertLogs(level='WARNING'):
            self.assertFalse(self.watch._validate_changes())

    def test_read_error_retries_and_editable_syntax_is_checked(self):
        changed = Mock()
        roots = self.configure_editable(changed)
        push = roots['dgm-pushover'] / 'pushover.py'
        with self.watch:
            push.write_text('def invalid(:')
            self.tick(5)
            with self.assertLogs(level='WARNING'):
                self.tick(15)
            changed.assert_not_called()
            push.write_text('valid = 123')
            self.tick(20)
            with patch.object(Path, 'read_bytes', side_effect=PermissionError('denied')):
                with self.assertLogs(level='WARNING'):
                    self.tick(30)
            changed.assert_not_called()
            with self.assertLogs(level='WARNING'):
                self.tick(40)
            changed.assert_called_once_with(('dgm-pushover: pushover.py',))

    def test_default_clock(self):
        watch = SourceWatch(self.root, self.project)
        self.assertIsInstance(watch.clock(), float)


class EditableRootTests(unittest.TestCase):
    def test_local_editable_checkout(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / 'with spaces'
            root.mkdir()
            for url in (root.as_uri(), 'file://localhost' + root.as_uri()[7:]):
                with self.subTest(url=url), patch('source_watch.metadata.distribution') as dist:
                    dist.return_value.read_text.return_value = json.dumps({
                        'url': url, 'dir_info': {'editable': True}})
                    self.assertEqual(editable_root('dgm-pushover'), root.resolve())
                    dist.assert_called_once_with('dgm-pushover')
                    dist.return_value.read_text.assert_called_once_with('direct_url.json')

    def test_missing_and_noneditable_metadata(self):
        with patch('source_watch.metadata.distribution', side_effect=metadata.PackageNotFoundError):
            self.assertIsNone(editable_root('dgm-pushover'))
        for raw in (None, '{}', '{"url": "file:///tmp/test", "dir_info": {"editable": false}}',
                    '{"url": "https://example.invalid/package.whl", "archive_info": {}}'):
            with self.subTest(raw=raw), patch('source_watch.metadata.distribution') as dist:
                dist.return_value.read_text.return_value = raw
                self.assertIsNone(editable_root('dgm-pushover'))

    def test_malformed_metadata_does_not_monitor_arbitrary_paths(self):
        bad = ['[]', '{"dir_info": []}', 'invalid json', '{"dir_info": {"editable": true}}']
        for url in ('https://example.invalid/checkout', 'file://remote/tmp/checkout',
                    'file:relative', 'file:///tmp/checkout?query', 'file:///tmp/checkout#fragment',
                    'file:///tmp/%00', 'file:///tmp/%FF', 123):
            bad.append(json.dumps({'dir_info': {'editable': True}, 'url': url}))
        for raw in bad:
            with self.subTest(raw=raw), patch('source_watch.metadata.distribution') as dist:
                dist.return_value.read_text.return_value = raw
                with self.assertLogs(level='WARNING'):
                    self.assertIsNone(editable_root('dgm-source-monitor'))
        with patch('source_watch.metadata.distribution', side_effect=OSError('unreadable')):
            with self.assertLogs(level='WARNING'):
                self.assertIsNone(editable_root('dgm-source-monitor'))


class RestartRequestTests(unittest.TestCase):
    def setUp(self):
        self.controller = Mock(_shutting_down=False, _shutdown_requested=False)
        self.request = RestartRequest(self.controller, '/trusted/holiday_display.py', ['--no-pushover'])

    def test_no_restart_without_request(self):
        with patch('source_watch.os.execv') as execute:
            self.assertIsNone(self.request.finish())
        execute.assert_not_called()

    def test_normal_shutdown_has_priority(self):
        for attribute in ('_shutting_down', '_shutdown_requested'):
            with patch.object(self.controller, attribute, True):
                self.request.request(('display.py',))
        self.controller.quit.assert_not_called()
        self.assertFalse(self.request.pending)

    def test_restart_requests_cleanup_once_and_exec_once(self):
        with patch('source_watch.os.execv') as execute, patch('source_watch.push_message') as notify:
            self.request.request(('display.py',))
            self.request.request(('element/display.py',))
            self.controller.quit.assert_called_once_with()
            execute.assert_not_called()
            self.assertIsNone(self.request.finish())
            self.assertIsNone(self.request.finish())
        execute.assert_called_once_with(sys.executable, [sys.executable,
            '/trusted/holiday_display.py', '--no-pushover'])
        notify.assert_called_once()
        self.assertIn('display.py', notify.call_args.args[0])

    def test_cleanup_failure_prevents_exec(self):
        self.controller.quit.side_effect = RuntimeError('cleanup failed')
        with self.assertLogs(level='ERROR'), patch('source_watch.os.execv') as execute:
            self.request.request(('display.py',))
            self.request.request(('display.py',))
            self.assertEqual(self.request.finish(), 1)
        execute.assert_not_called()
        self.controller.quit.assert_called_once()

    def test_exec_failure_returns_error_without_retry(self):
        self.request.request(('display.py',))
        with self.assertLogs(level='ERROR'), patch('source_watch.push_message'), \
             patch('source_watch.os.execv', side_effect=OSError('exec failed')) as execute:
            self.assertEqual(self.request.finish(), 1)
            self.assertIsNone(self.request.finish())
        execute.assert_called_once()


class LiveRestartTests(unittest.TestCase):
    def test_real_exec_replaces_child_after_cleanup(self):
        """Exercise the actual exec path, isolated from GUI, hardware and network."""
        import os
        import subprocess
        import textwrap

        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = base / 'project with spaces'
            project.mkdir()
            entry = project / 'holiday_display.py'
            entry.write_text(textwrap.dedent('''\
                import json
                import os
                from pathlib import Path
                import sys
                from unittest.mock import Mock
                import source_watch
                from global_vars import Vars

                project = Path(__file__).resolve().parent
                marker = project / 'restart-state.json'
                current = [os.getpid(), sys.argv, os.getcwd()]
                if marker.exists():
                    original, events = json.loads(marker.read_text())
                    assert current == original, (current, original)
                    assert events == ['cleanup', 'cancel', 'destroy']
                    assert (project / 'display.py').read_text() == 'value = 12345'
                    print('PASS: real exec preserved PID, arguments and cwd')
                    sys.exit(0)

                Vars.PUSHOVER_ENABLED = False
                source_watch.editable_root = lambda name: None
                events = []
                controller = Mock(_shutting_down=False, _shutdown_requested=False)
                controller.quit.side_effect = lambda: events.append('cleanup')
                root = Mock()
                root.after.return_value = 'timer'
                root.after_cancel.side_effect = lambda job: events.append('cancel')
                root.destroy.side_effect = lambda: events.append('destroy')
                now = 0
                request = source_watch.RestartRequest(controller, Path(__file__).resolve(), sys.argv[1:])
                with source_watch.SourceWatch(root, project, on_change=request.request,
                                              clock=lambda: now) as watch:
                    (project / 'display.py').write_text('value = 12345')
                    now = 5
                    watch.poll()
                    assert not request.pending
                    now = 15
                    watch.poll()
                    assert request.pending == ('display.py',)
                root.destroy()
                marker.write_text(json.dumps([current, events]))
                sys.exit(request.finish())
                '''), encoding='utf-8')
            (project / 'display.py').write_text('value = 1', encoding='utf-8')
            env = os.environ.copy()
            # Use the application adapter and the same installed monitor as the parent.
            import source_monitor
            env['PYTHONPATH'] = os.pathsep.join((
                str(Path(__file__).resolve().parents[1]),
                str(Path(source_monitor.__file__).resolve().parents[1]),
            ))
            env.pop('PUSHOVER_APP_TOKEN', None)
            result = subprocess.run([sys.executable, str(entry), '--no-pushover', 'space arg'],
                                    cwd=base, env=env, capture_output=True, text=True,
                                    timeout=20, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('PASS: real exec preserved PID, arguments and cwd', result.stdout)
