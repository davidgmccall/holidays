"""Headless checks for controller file actions and menu idempotency."""
import os
import sys
import types
import tempfile
import unittest
from unittest.mock import Mock, patch

if 'pushover' not in sys.modules:
    try:
        import pushover
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')
from display import Display


class FileMenuTests(unittest.TestCase):
    def controller(self):
        obj = Display.__new__(Display)
        for name in ('importParentMenu', 'exportImagesParentMenu', 'saveParentMenu', 'saveAsParentMenu', 'undoParentMenu', 'redoParentMenu', 'cutParentMenu', 'copyParentMenu', 'pasteParentMenu'):
            setattr(obj, name, None)
        return obj

    def test_file_and_edit_menus_are_installed_once(self):
        obj = self.controller()
        menu = Mock()
        names = ('addImportMenu', 'addExportImagesMenu', 'addSaveMenu', 'addSaveAsMenu', 'addUndoMenu', 'addRedoMenu', 'addCutMenu', 'addCopyMenu', 'addPasteMenu')
        for name in names:
            getattr(obj, name)(menu)
        self.assertEqual(menu.add_command.call_count, len(names))
        for name in names:
            getattr(obj, name)(Mock())
        self.assertEqual(menu.add_command.call_count, len(names))
        commands = {c.kwargs['label']: c.kwargs['command'] for c in menu.add_command.call_args_list}
        obj.copy = Mock()
        commands['Cut']()
        commands['Copy']()
        obj.copy.assert_any_call(erase=True)
        obj.copy.assert_any_call(erase=False)

    def test_save_as_uses_current_filename_and_saves_selected_path(self):
        obj = self.controller()
        obj.file = '/tmp/holiday.led'
        obj._saveToPath = Mock()
        with patch('display.asksaveasfilename', return_value='/tmp/new.hol') as ask:
            obj.saveAs()
        self.assertEqual(ask.call_args.kwargs['initialfile'], 'holiday.hol')
        self.assertEqual(ask.call_args.kwargs['initialdir'], '/tmp')
        obj._saveToPath.assert_called_once_with('/tmp/new.hol')

    def test_save_as_cancel_does_not_write_and_untitled_omits_initialfile(self):
        obj = self.controller()
        obj.file = None
        obj._saveToPath = Mock()
        with patch('display.asksaveasfilename', return_value='') as ask:
            obj.saveAs()
        self.assertNotIn('initialfile', ask.call_args.kwargs)
        obj._saveToPath.assert_not_called()

    def test_save_dispatches_to_save_as_or_existing_file(self):
        obj = self.controller()
        obj.saveAs = Mock()
        obj.dumpJson = Mock()
        obj.file = None
        obj.save()
        obj.saveAs.assert_called_once()
        obj.file = 'existing.hol'
        obj.save()
        obj.dumpJson.assert_called_once()

    def test_dump_json_requires_file(self):
        obj = self.controller()
        obj.file = None
        with self.assertRaisesRegex(ValueError, 'No .hol file'):
            obj.dumpJson()

    def test_remove_test_ignores_empty_and_non_test_playlists(self):
        obj = self.controller()
        obj.displayElements = []
        obj.removeTest()
        obj.displayElements = [Mock(), Mock()]
        obj.removeTest()
        self.assertEqual(len(obj.displayElements), 2)

if __name__ == '__main__':
    unittest.main()

class ExportImagesTests(unittest.TestCase):
    def controller(self):
        obj = Display.__new__(Display)
        obj.animate = False
        obj.setAnimation = Mock()
        obj.lastExportDirName = None
        obj.file = '/tmp/show.hol'
        obj.displayElements = []
        return obj

    def test_export_cancel_does_not_modify_destination(self):
        obj = self.controller()
        with patch('display.askdirectory', return_value='') as ask:
            obj.exportImages()
        self.assertIsNone(obj.lastExportDirName)
        self.assertEqual(ask.call_args.kwargs['title'], 'Export Image Directory')
        self.assertTrue(ask.call_args.kwargs['mustexist'])

    def test_export_image_skips_other_element_types_and_uses_prior_directory(self):
        from element.image_display import ImageDisplayElement
        obj = self.controller()
        obj.lastExportDirName = '/previous'
        image_element = Mock(spec=ImageDisplayElement)
        image_element.getImage.return_value = Mock()
        obj.displayElements = [object(), image_element]
        with patch('display.askdirectory', return_value='/output') as ask, patch('display.os.path.exists', return_value=False):
            obj.exportImages()
        self.assertEqual(ask.call_args.kwargs['initialdir'], '/previous')
        self.assertEqual(obj.lastExportDirName, '/output')
        image_element.getImage.return_value.save.assert_called_once_with('/output/show.2.png')

    def test_export_avoids_existing_filenames(self):
        from element.image_display import ImageDisplayElement
        obj = self.controller()
        image_element = Mock(spec=ImageDisplayElement)
        image_element.getImage.return_value = Mock()
        obj.displayElements = [image_element]
        with patch('display.askdirectory', return_value='/output'), patch('display.os.path.exists', side_effect=[True, True, False]):
            obj.exportImages()
        image_element.getImage.return_value.save.assert_called_once_with('/output/show.1b.png')
