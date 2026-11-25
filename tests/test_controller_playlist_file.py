"""Headless controller file loading and playlist selection regression tests."""
import io
import os
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

if 'pushover' not in sys.modules:
    try:
        import pushover  # noqa: F401
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')

from display import Display
from global_vars import Vars


class ControllerPlaylistFileTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.displayElements = [Mock(name='original')]
        c.displayIndex = 0
        c.file = None
        c.lastFileOpened = None
        c.editMode = False
        c.animate = False
        c.setDisplayElement = Mock()
        c.clearUndos = Mock()
        c.paint = Mock()
        return c

    def test_missing_path_records_last_requested_file_without_replacing_playlist(self):
        c = self.controller()
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'missing.hol')
            c.openFile(path)
            self.assertEqual(c.lastFileOpened, path)
        self.assertEqual(len(c.displayElements), 1)
        c.setDisplayElement.assert_not_called()

    def test_open_file_replace_resets_loaded_elements_and_closes_file(self):
        c = self.controller()
        source = Mock()
        source.name = 'loaded.hol'
        loaded = [Mock(name='one'), Mock(name='two')]
        with patch('display.load_hol_json', return_value=loaded) as loader:
            c.openFile(source, Vars.REPLACE, holActual='holiday')
        loader.assert_called_once_with(source, holActual='holiday')
        self.assertEqual(c.displayElements, loaded)
        for item in loaded:
            item.reset.assert_called_once_with()
        self.assertEqual(c.file, 'loaded.hol')
        self.assertEqual(c.lastFileOpened, 'loaded.hol')
        source.close.assert_called_once_with()
        c.setDisplayElement.assert_called_once_with(0)
        c.clearUndos.assert_called_once_with()

    def test_open_file_closes_stream_when_loader_raises(self):
        c = self.controller()
        source = Mock()
        original = c.displayElements
        with patch('display.load_hol_json', side_effect=RuntimeError('load failed')):
            with self.assertRaisesRegex(RuntimeError, 'load failed'):
                c.openFile(source)
        source.close.assert_called_once_with()
        self.assertIs(c.displayElements, original)
        c.clearUndos.assert_not_called()

    def test_open_file_closes_stream_when_reset_raises(self):
        c = self.controller()
        source = Mock()
        element = Mock()
        element.reset.side_effect = RuntimeError('reset failed')
        with patch('display.load_hol_json', return_value=[element]):
            with self.assertRaisesRegex(RuntimeError, 'reset failed'):
                c.openFile(source)
        source.close.assert_called_once_with()

    def test_failed_initialization_preserves_playlist(self):
        for mode in (Vars.REPLACE, Vars.MERGE):
            with self.subTest(mode=mode):
                c = self.controller()
                original = c.displayElements
                old = original[0]
                source = Mock()
                incoming = Mock()
                incoming.reset.side_effect = RuntimeError('reset failed')
                with patch('display.load_hol_json', return_value=[incoming]), \
                     patch.object(c, '_releasePlaylistVideos') as release:
                    with self.assertRaisesRegex(RuntimeError, 'reset failed'):
                        c.openFile(source, mode)
                self.assertIs(c.displayElements, original)
                self.assertEqual(c.displayElements, [old])
                old.reset.assert_not_called()
                release.assert_called_once_with([incoming])
                c.setDisplayElement.assert_not_called()
                c.clearUndos.assert_not_called()
                source.close.assert_called_once_with()

    def test_open_file_merge_preserves_existing_playlist_and_file(self):
        c = self.controller()
        old = c.displayElements[0]
        old_file = 'original.hol'
        c.file = old_file
        source = Mock()
        source.name = 'merge.hol'
        added = Mock()
        with patch('display.load_hol_json', return_value=[added]):
            c.openFile(source, Vars.MERGE)
        self.assertEqual(c.displayElements, [old, added])
        old.reset.assert_called_once_with()
        added.reset.assert_called_once_with()
        self.assertEqual(c.file, old_file)
        self.assertEqual(c.lastFileOpened, 'merge.hol')
        source.close.assert_called_once_with()

    def test_open_file_existing_path_opens_binary_stream(self):
        c = self.controller()
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'existing.hol')
            with open(path, 'wb') as stream:
                stream.write(b'[]')
            with patch('display.load_hol_json', return_value=[]) as loader:
                c.openFile(path)
            self.assertTrue(loader.call_args.args[0].closed)
            self.assertEqual(c.lastFileOpened, path)
            self.assertEqual(c.file, path)

    def test_open_dialog_cancel_does_not_load(self):
        c = self.controller()
        c.openFile = Mock()
        with patch('display.askopenfile', return_value=None) as chooser:
            c.open()
        c.openFile.assert_called_once_with(None, Vars.REPLACE)
        self.assertEqual(chooser.call_args.kwargs['mode'], 'rb')

    def test_merge_dialog_sets_title_and_existing_file_location(self):
        c = self.controller()
        c.file = '/tmp/playlist.hol'
        c.openFile = Mock()
        with patch('display.askopenfile', return_value=None) as chooser:
            c.open(Vars.MERGE)
        opts = chooser.call_args.kwargs
        self.assertEqual(opts['title'], 'Merge')
        self.assertEqual(opts['initialfile'], 'playlist.hol')
        self.assertEqual(opts['initialdir'], '/tmp')
        c.openFile.assert_called_once_with(None, Vars.MERGE)

    def test_open_and_merge_menu_commands_are_registered_once(self):
        c = self.controller()
        c.openParentMenu = None
        c.mergeParentMenu = None
        menu = Mock()
        c.addOpenMenu(menu)
        c.addOpenMenu(menu)
        c.addMergeMenu(menu)
        c.addMergeMenu(menu)
        self.assertEqual(menu.add_command.call_count, 2)
        self.assertEqual([call.kwargs['label'] for call in menu.add_command.call_args_list], ['Open', 'Merge'])

    def test_selection_menu_registration_and_actions(self):
        c = self.controller()
        c.clearSelectionParentMenu = None
        c.selectAllParentMenu = None
        menu = Mock()
        c.addClearSelectionMenu(menu)
        c.addClearSelectionMenu(menu)
        c.addSelectAllMenu(menu)
        c.addSelectAllMenu(menu)
        self.assertEqual(menu.add_command.call_count, 2)
        c.selectionOn = True
        menu.add_command.call_args_list[0].kwargs['command']()
        self.assertFalse(c.selectionOn)
        c.numPixelsX, c.numPixelsY = 32, 16
        menu.add_command.call_args_list[1].kwargs['command']()
        self.assertTrue(c.selectionOn)
        self.assertEqual((c.endSelectionX, c.endSelectionY), (32, 16))

    def test_remove_test_swallows_bad_playlist_state(self):
        c = self.controller()
        c.displayElements = None
        c.removeTest()
        self.assertIsNone(c.displayElements)


if __name__ == '__main__':
    unittest.main()
