"""Regression tests for deliberately narrow exception boundaries."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from display import Display
from syncer.syncer import Syncer


class ExceptionBoundaryTests(unittest.TestCase):
    def test_invalid_playlist_is_not_silently_ignored(self):
        controller = Display.__new__(Display)
        controller.displayElements = 42
        with self.assertRaises(TypeError):
            controller.removeTest()

    def test_missing_scaling_modes_are_skipped(self):
        menu = Mock()
        with patch('display.Image', SimpleNamespace(NEAREST=0)):
            Display._addScalingCommands(menu, Mock())
        self.assertEqual(menu.add_command.call_count, 1)
        self.assertEqual(menu.add_command.call_args.kwargs['label'], 'Nearest Scaling')

    def test_scaling_menu_failure_is_visible(self):
        menu = Mock()
        menu.add_command.side_effect = TypeError('menu failure')
        with self.assertRaisesRegex(TypeError, 'menu failure'):
            Display._addScalingCommands(menu, Mock())

    def test_sync_cleanup_ignores_os_errors_not_programming_errors(self):
        sync = Syncer(True, simulate=True)
        with patch('syncer.syncer.os.rmdir', side_effect=PermissionError):
            sync.stop()
        with patch('syncer.syncer.os.rmdir', side_effect=TypeError):
            with self.assertRaises(TypeError):
                sync.stop()
