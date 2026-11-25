"""Headless coverage for controller file and selection operations."""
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


class ControllerFileSelectionCoverageTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.displayElements = [Mock()]
        c.displayIndex = 0
        c.file = None
        c.animate = False
        c.editMode = False
        c.setAnimation = Mock()
        c.paint = Mock()
        c.numPixelsX = 64
        c.numPixelsY = 32
        return c

    def test_save_without_file_delegates_to_save_as(self):
        c = self.controller()
        c.saveAs = Mock()
        c.save()
        c.saveAs.assert_called_once_with()

    def test_save_existing_file_delegates_to_dump_json(self):
        c = self.controller()
        c.file = 'existing.hol'
        c.dumpJson = Mock()
        c.save()
        c.dumpJson.assert_called_once_with()

    def test_dump_json_requires_selected_file(self):
        c = self.controller()
        with self.assertRaisesRegex(ValueError, 'No .hol file selected'):
            c.dumpJson()

    def test_dump_json_saves_to_selected_path(self):
        c = self.controller()
        c.file = '/tmp/example.hol'
        c._saveToPath = Mock()
        c.dumpJson()
        c._saveToPath.assert_called_once_with('/tmp/example.hol')

    def test_save_as_cancel_does_not_write(self):
        c = self.controller()
        c._saveToPath = Mock()
        with patch('display.asksaveasfilename', return_value=''):
            c.saveAs()
        c._saveToPath.assert_not_called()

    def test_save_as_existing_file_supplies_initial_directory(self):
        c = self.controller()
        c.file = '/tmp/old.led'
        c._saveToPath = Mock()
        with patch('display.asksaveasfilename', return_value='/tmp/new.hol') as dialog:
            c.saveAs()
        self.assertEqual(dialog.call_args.kwargs['initialfile'], 'old.hol')
        self.assertEqual(dialog.call_args.kwargs['initialdir'], '/tmp')
        c._saveToPath.assert_called_once_with('/tmp/new.hol')

    def test_save_to_path_records_filename_without_opening_stream(self):
        c = self.controller()
        c.file = 'previous.hol'
        c.removeTest = Mock()
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'new.hol')
            def write_file(filename, elements):
                with open(filename, 'wb') as output:
                    output.write(b'[]')
            with patch('display.save_playlist_atomic', side_effect=write_file) as save, \
                 patch('display.open', create=True) as opener:
                c._saveToPath(path)
            save.assert_called_once_with(path, c.displayElements)
            opener.assert_not_called()
            self.assertEqual(c.file, path)
            with open(path, 'rb') as stream:
                self.assertEqual(stream.read(), b'[]')
        c.removeTest.assert_called_once_with()

    def test_repeated_save_uses_same_filename(self):
        c = self.controller()
        c.file = 'existing.hol'
        with patch('display.save_playlist_atomic') as save:
            c.save()
            c.save()
        self.assertEqual(save.call_count, 2)
        self.assertEqual(c.file, 'existing.hol')

    def test_clear_selection_disables_selection_and_paints(self):
        c = self.controller()
        c.selectionOn = True
        c.clearSelection()
        self.assertFalse(c.selectionOn)
        c.paint.assert_called_once_with()

    def test_select_all_uses_display_dimensions(self):
        c = self.controller()
        c.selectionOn = False
        c.selectAll()
        self.assertTrue(c.selectionOn)
        self.assertEqual((c.startSelectionX, c.startSelectionY,
                          c.endSelectionX, c.endSelectionY), (0, 0, 64, 32))
        c.paint.assert_called_once_with()

    def test_remove_test_keeps_only_element(self):
        c = self.controller()
        c.removeTest()
        self.assertEqual(len(c.displayElements), 1)

    def test_remove_test_discards_leading_test_element(self):
        from element import TestDisplayElement
        c = self.controller()
        test_element = TestDisplayElement()
        actual = Mock()
        c.displayElements = [test_element, actual]
        c.removeTest()
        self.assertEqual(c.displayElements, [actual])

    def test_save_menu_registered_only_once(self):
        c = self.controller()
        c.saveParentMenu = None
        menu = Mock()
        c.addSaveMenu(menu)
        c.addSaveMenu(menu)
        menu.add_command.assert_called_once()

    def test_failed_save_preserves_placeholder_and_file(self):
        from element import TestDisplayElement
        c = self.controller()
        c.file = 'existing.hol'
        previous = c.file
        c.displayElements = [TestDisplayElement(), Mock()]
        original = c.displayElements[:]
        with patch('display.save_playlist_atomic', side_effect=OSError('write failed')) as save:
            with self.assertRaisesRegex(OSError, 'write failed'):
                c._saveToPath('new.hol')
        save.assert_called_once_with('new.hol', original[1:])
        self.assertEqual(c.displayElements, original)
        self.assertEqual(c.file, previous)


if __name__ == '__main__':
    unittest.main()
