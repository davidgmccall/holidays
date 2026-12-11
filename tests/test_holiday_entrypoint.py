"""Headless command-line and lifecycle coverage for the application entry point."""
import contextlib
import io
import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('PUSHOVER_APP_TOKEN', '')
try:
    from PySide6.QtGui import QGuiApplication
except ImportError:
    pyside = types.ModuleType('PySide6')
    pyside.__path__ = []
    qtgui = types.ModuleType('PySide6.QtGui')
    qtgui.QGuiApplication = Mock()
    sys.modules['PySide6'] = pyside
    sys.modules['PySide6.QtGui'] = qtgui

import holiday_display as entry
from global_vars import Vars


class EntryPointCoverageTests(unittest.TestCase):
    def setUp(self):
        self.saved = {key: getattr(Vars, key) for key in (
            'LEFT', 'RIGHT', 'INPIN', 'OUTPIN', 'SIMULATE', 'DEBUG', 'TRACE',
            'SCREEN_X_WIDTH', 'SCREEN_Y_HEIGHT', 'DISPLAY_X_WIDTH',
            'DISPLAY_Y_HEIGHT', 'GRID_X_STEP_WIDTH', 'GRID_Y_STEP_HEIGHT',
            'PREFERRED_IMAGE_X_WIDTH', 'PREFERRED_IMAGE_Y_HEIGHT',
            'PROPERORIENTATION', 'PUSHOVER_ENABLED')}
        Vars.LEFT = Vars.RIGHT = False
        Vars.INPIN, Vars.OUTPIN = 17, 27
        Vars.DEBUG = Vars.TRACE = False
        self.root = Mock()
        self.root.winfo_screenheight.return_value = 800
        self.root.winfo_screenwidth.return_value = 1200
        screen = Mock()
        screen.size.return_value.toTuple.return_value = (1200, 800)
        self.qt = Mock()
        self.qt.screens.return_value = [screen]
        self.prog = Mock()
        self.prog.animate = True
        self.prog._shutting_down = self.prog._shutdown_requested = False
        self.output = io.StringIO()
        self.err = io.StringIO()
        self.patches = [
            patch.object(entry, 'Tk', return_value=self.root),
            patch.object(entry, 'QGuiApplication', return_value=self.qt),
            patch.object(entry, 'Display', return_value=self.prog),
            patch.object(entry, 'SourceWatch'),
            patch.object(entry, 'push_message'),
            contextlib.redirect_stdout(self.output),
            contextlib.redirect_stderr(self.err),
        ]
        for item in self.patches:
            item.__enter__()

    def tearDown(self):
        for item in reversed(self.patches):
            item.__exit__(None, None, None)
        for key, value in self.saved.items():
            setattr(Vars, key, value)

    def run_app(self, *args):
        return entry.main(['holiday_display.py', *args])

    def test_script_entrypoint_exits_after_mainloop(self):
        import runpy
        with patch('tkinter.Tk', return_value=self.root), \
             patch('PySide6.QtGui.QGuiApplication', return_value=self.qt), \
             patch('display.Display', return_value=self.prog), \
             patch('source_watch.SourceWatch'), \
             patch.dict(os.environ), patch.object(sys, 'pycache_prefix', sys.pycache_prefix), \
             patch.object(sys, 'argv', ['holiday_display.py', '--no-pushover']), \
             self.assertRaises(SystemExit) as result:
            runpy.run_path(entry.__file__, run_name='__main__')
        self.assertIsNone(result.exception.code)
        self.root.destroy.assert_called_once()

    def test_default_argv_uses_process_arguments(self):
        with patch.object(sys, 'argv', ['holiday_display.py', '--no-pushover']):
            entry.main()
        self.assertFalse(Vars.PUSHOVER_ENABLED)
        self.root.destroy.assert_called_once()

    def test_startup_prints_version_before_gui_initialization(self):
        expected = f"Holiday Display version {entry.__version__}"

        def create_root():
            self.assertEqual(self.output.getvalue().splitlines(), [expected])
            return self.root

        with patch.object(entry, 'Tk', side_effect=create_root):
            self.run_app('--no-pushover')
        self.assertEqual(self.output.getvalue().splitlines().count(expected), 1)

    def test_default_lifecycle_and_key_bindings(self):
        self.run_app()
        self.prog.openFile.assert_called_once_with(None, holActual=None)
        self.prog.clearUndos.assert_called_once()
        self.root.mainloop.assert_called_once()
        self.root.destroy.assert_called_once()
        self.root.protocol.assert_called_once_with('WM_DELETE_WINDOW', self.prog.quit)
        self.assertGreater(self.root.bind.call_count, 35)
        self.root.after.assert_not_called()
        entry.SourceWatch.assert_called_once()
        self.assertEqual(entry.SourceWatch.call_args.args,
                         (self.root, Path(entry.__file__).resolve().parent))
        self.assertIsNone(entry.SourceWatch.call_args.kwargs['season_path'])
        self.assertTrue(callable(entry.SourceWatch.call_args.kwargs['on_change']))
        entry.SourceWatch.return_value.__enter__.assert_called_once_with()
        entry.SourceWatch.return_value.__exit__.assert_called_once_with(None, None, None)

    def test_no_auto_restart_and_default_reset(self):
        self.run_app('--no-auto-restart', '--no-pushover')
        entry.SourceWatch.assert_not_called()
        self.assertIn('auto restart= False', self.output.getvalue())
        self.run_app('--no-pushover')
        entry.SourceWatch.assert_called_once()
        self.assertIn('auto restart= True', self.output.getvalue())

    def test_restart_executes_after_mainloop_and_destroy(self):
        events = []
        def mainloop():
            entry.SourceWatch.call_args.kwargs['on_change'](('display.py',))
            events.append('mainloop returned')
        self.root.mainloop.side_effect = mainloop
        self.prog.quit.side_effect = lambda: events.append('quit')
        self.root.destroy.side_effect = lambda: events.append('destroy')
        with patch('source_watch.os.execv', side_effect=lambda *args: events.append('exec')) as execute, \
             patch('source_watch.push_message'):
            self.run_app('--no-pushover', 'noauto', 'demo.hol')
        self.assertEqual(events, ['quit', 'mainloop returned', 'destroy', 'exec'])
        execute.assert_called_once_with(sys.executable, [sys.executable,
            str(Path(entry.__file__).resolve()), '--no-pushover', 'noauto', 'demo.hol'])
        entry.SourceWatch.return_value.__exit__.assert_called_once()

    def test_mainloop_failure_after_request_does_not_exec(self):
        def mainloop():
            entry.SourceWatch.call_args.kwargs['on_change'](('display.py',))
            raise RuntimeError('event loop failed')
        self.root.mainloop.side_effect = mainloop
        with patch('source_watch.os.execv') as execute, \
             self.assertRaisesRegex(RuntimeError, 'event loop failed'):
            self.run_app('--no-pushover')
        self.prog.quit.assert_called_once_with()
        self.root.destroy.assert_called_once_with()
        execute.assert_not_called()

    def test_no_auto_restart_disables_seasons_monitoring_too(self):
        with patch.object(entry.os.path, 'isfile', return_value=True), \
             patch.object(entry, 'Seasons'):
            self.run_app('--no-auto-restart', 'seasons=calendar.json', 'demo.hol')
        entry.SourceWatch.assert_not_called()
        self.prog.openFile.assert_called_once_with('demo.hol', holActual=None)

    def test_no_pushover_and_default_reset(self):
        self.run_app('--no-pushover')
        self.assertFalse(Vars.PUSHOVER_ENABLED)
        entry.push_message.assert_not_called()
        self.root.mainloop.assert_called_once()
        self.run_app()
        self.assertTrue(Vars.PUSHOVER_ENABLED)
        entry.push_message.assert_called_once()

    def test_missing_pushover_allows_startup(self):
        with patch.object(entry, 'application_token', return_value=''):
            self.run_app()
        self.assertTrue(Vars.PUSHOVER_ENABLED)
        self.root.mainloop.assert_called_once()
        self.root.destroy.assert_called_once()

    def test_nonanimated_mode_schedules_paint(self):
        self.prog.animate = False
        self.run_app('noanimate')
        self.root.after.assert_called_once_with(1500, self.prog.paint)

    def test_images_and_videos_are_added(self):
        self.run_app('demo.hol', 'one.PNG', 'two.jpeg', 'clip.MP4', 'other.gif')
        self.prog.openFile.assert_called_once_with('demo.hol', holActual=None)
        self.prog.addImage.assert_any_call(imageFileName='one.PNG')
        self.prog.addImage.assert_any_call(imageFileName='two.jpeg')
        self.prog.addVideo.assert_any_call(videoFileName='clip.MP4')
        self.prog.addVideo.assert_any_call(videoFileName='other.gif')

    def test_help_and_unknown_arguments_exit_before_display(self):
        for args in [('help',), ('not-an-option',)]:
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.run_app(*args)
        self.prog.openFile.assert_not_called()
        entry.SourceWatch.assert_not_called()

    def test_explicit_dimensions_and_position(self):
        self.run_app('display=320,180', 'grid=20,20', 'preferred=640,360',
                     'screen=1000,700', '+12-34')
        self.assertEqual((Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT), (320, 180))
        self.assertEqual((Vars.SCREEN_X_WIDTH, Vars.SCREEN_Y_HEIGHT), (1000, 700))
        self.root.geometry.assert_called_once_with('658x194+12-34')

    def test_unknown_dimension_option_preserves_explicit_display_size(self):
        self.run_app('display=320,180', 'unknown=10,20')
        self.assertEqual((Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT), (320, 180))

    def test_debug_trace_and_simulation_flags(self):
        self.run_app('debug', 'trace', 'simulate', 'inpin=5', 'outpin=6')
        self.assertTrue(Vars.DEBUG)
        self.assertTrue(Vars.TRACE)
        self.assertTrue(Vars.SIMULATE)
        self.assertEqual((Vars.INPIN, Vars.OUTPIN), (5, 6))

    def test_invalid_matching_pins_exit(self):
        with self.assertRaises(SystemExit):
            self.run_app('inpin=8', 'outpin=8')
        self.assertIn('cannot equal', self.err.getvalue())

    def test_both_sync_roles_exit(self):
        with patch.object(entry, 'Syncer', return_value=Mock()), self.assertRaises(SystemExit):
            self.run_app('left', 'right')
        self.assertIn('Either LEFT or RIGHT', self.err.getvalue())

    def test_left_sync_uses_filename_override(self):
        syncer = Mock()
        syncer.filename.return_value = 'side.left'
        with patch.object(entry, 'Syncer', return_value=syncer):
            self.run_app('left', 'demo.hol')
        syncer.filename.assert_called_once_with('demo.hol')
        self.prog.openFile.assert_called_once_with('side.left', holActual=None)

    def test_right_sync_swaps_default_pins(self):
        with patch.object(entry, 'Syncer', return_value=Mock()):
            self.run_app('right', 'inpin=7')
        self.assertEqual((Vars.INPIN, Vars.OUTPIN), (7, 17))

    def test_season_file_autoselects_holiday(self):
        season = Mock()
        season.get_file_name_and_actual.return_value = ('winter.hol', '12/25')
        with patch.object(entry.os.path, 'isfile', return_value=True), \
             patch.object(entry, 'Seasons', return_value=season):
            self.run_app('seasons=calendar.json')
        self.prog.openFile.assert_called_once_with('winter.hol', holActual='12/25')
        self.assertEqual(entry.SourceWatch.call_args.kwargs['season_path'], 'calendar.json')

    def test_missing_season_file_is_rejected(self):
        with patch.object(entry.os.path, 'isfile', return_value=False), \
             self.assertRaises(SystemExit) as result:
            self.run_app('seasons=missing.json')
        self.assertEqual(result.exception.code, 1)
        self.assertIn('ERROR: Seasons file', self.err.getvalue())
        self.assertIn('missing.json', self.err.getvalue())
        entry.Display.assert_not_called()
        self.root.mainloop.assert_not_called()
        self.root.destroy.assert_called_once()

    def test_fullscreen_portrait_binds_click(self):
        self.root.winfo_screenheight.return_value = 1200
        self.root.winfo_screenwidth.return_value = 800
        self.qt.screens.return_value = []
        self.run_app('fullscreen')
        self.root.attributes.assert_called_once_with('-fullscreen', True)
        self.root.overrideredirect.assert_called_once_with(1)
        self.root.bind.assert_any_call('<Button-1>', self.prog.fullscreenClick)

    def test_fullscreen_landscape_warns(self):
        self.run_app('fullscreen')
        self.assertIn('Fullscreen not enabled', self.output.getvalue())
        self.root.attributes.assert_not_called()

    def test_mainloop_exception_still_destroys_root(self):
        self.root.mainloop.side_effect = RuntimeError('loop failed')
        with self.assertRaisesRegex(RuntimeError, 'loop failed'):
            self.run_app()
        self.root.destroy.assert_called_once()
        self.assertIs(entry.SourceWatch.return_value.__exit__.call_args.args[0], RuntimeError)

    def test_smaller_monitor_and_disabled_flags(self):
        screen = Mock()
        screen.size.return_value.toTuple.return_value = (1000, 600)
        self.qt.screens.return_value = [screen]
        self.run_app('fullscreen', 'nofullscreen', 'animate', 'noanimate', 'auto', 'noauto')
        self.assertEqual((Vars.SCREEN_X_WIDTH, Vars.SCREEN_Y_HEIGHT), (1000, 600))
        self.assertFalse(entry.Display.call_args.kwargs['animate'])
        self.assertFalse(entry.Display.call_args.kwargs['fullscreen'])
        self.assertFalse(entry.Display.call_args.kwargs['autoSunSetRise'])

    def test_side_file_selects_role(self):
        for suffix, left in [('left', True), ('right', False)]:
            with self.subTest(suffix=suffix):
                Vars.LEFT = Vars.RIGHT = False
                Vars.INPIN, Vars.OUTPIN = 17, 27
                with patch.object(entry, 'Syncer') as syncer:
                    syncer.return_value.filename.return_value = 'demo.' + suffix
                    self.run_app('demo.' + suffix)
                    self.assertEqual(syncer.call_args.args[0], left)
                    self.assertEqual((Vars.LEFT, Vars.RIGHT), (left, not left))

    def test_explicit_right_output_pin(self):
        with patch.object(entry, 'Syncer'):
            self.run_app('right', 'demo.right', 'outpin=9')
        self.assertEqual((Vars.INPIN, Vars.OUTPIN), (27, 9))

    def test_season_respects_explicit_settings_and_file(self):
        with patch.object(entry.os.path, 'isfile', return_value=True), patch.object(entry, 'Seasons') as seasons:
            self.run_app('seasons=calendar.json', 'demo.hol', 'noanimate', 'noauto')
        seasons.return_value.get_file_name_and_actual.assert_not_called()
        self.prog.openFile.assert_called_once_with('demo.hol', holActual=None)
        self.assertFalse(entry.Display.call_args.kwargs['animate'])
        self.assertFalse(entry.Display.call_args.kwargs['autoSunSetRise'])


if __name__ == '__main__':
    unittest.main()
