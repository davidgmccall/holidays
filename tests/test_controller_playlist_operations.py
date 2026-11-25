"""Headless regression tests for playlist manipulation and image export."""
import os
import sys
import types
import unittest
from unittest.mock import Mock, patch

if 'pushover' not in sys.modules:
    try:
        import pushover
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')
from display import Display


class PlaylistOperationsTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.animate = False
        c.setAnimation = Mock()
        c.inSaveUndo = True
        c.cancelUndo = False
        c.displayElements = ['first', 'second', 'third']
        c.displayIndex = 1
        c.setDisplayElement = Mock()
        return c

    def test_move_within_playlist_both_directions(self):
        for direction, expected in ((-1, ['second', 'first', 'third']),
                                    (1, ['first', 'third', 'second'])):
            with self.subTest(direction=direction):
                c = self.controller()
                c.move(direction)
                self.assertEqual(c.displayElements, expected)
                c.setDisplayElement.assert_called_once_with(1 + direction)
                self.assertFalse(c.cancelUndo)

    def test_move_beyond_boundaries_cancels_undo(self):
        for index, direction in ((0, -1), (2, 1)):
            with self.subTest(index=index, direction=direction):
                c = self.controller()
                c.displayIndex = index
                c.move(direction)
                self.assertEqual(c.displayElements, ['first', 'second', 'third'])
                c.setDisplayElement.assert_not_called()
                self.assertTrue(c.cancelUndo)

    def test_delete_all_replaces_playlist_and_clears_file(self):
        c = self.controller()
        c.file = 'saved.hol'
        with patch('display.TestDisplayElement', return_value='test'):
            c.deleteAll()
        self.assertEqual(c.displayElements, ['test'])
        self.assertIsNone(c.file)
        c.setDisplayElement.assert_called_once_with(1)

    def test_delete_middle_and_last_element(self):
        for index, expected in ((1, ['first', 'third']), (2, ['first', 'second'])):
            with self.subTest(index=index):
                c = self.controller()
                c.displayIndex = index
                c.delete()
                self.assertEqual(c.displayElements, expected)
                c.setDisplayElement.assert_called_once_with(max(index, len(expected)))

    def test_delete_only_element_inserts_test_element(self):
        c = self.controller()
        c.displayElements = ['only']
        c.displayIndex = 0
        with patch('display.TestDisplayElement', return_value='test'):
            c.delete()
        self.assertEqual(c.displayElements, ['test'])
        c.setDisplayElement.assert_called_once_with(1)

    def test_export_image_with_and_without_existing_filename(self):
        for last in (None, '/tmp/photos/previous.png'):
            with self.subTest(last=last):
                c = self.controller()
                c.lastImageFileName = last
                c.image = Mock()
                with patch('display.asksaveasfilename', return_value='/tmp/output.png') as chooser:
                    c.exportImage()
                c.image.save.assert_called_once_with('/tmp/output.png')
                opts = chooser.call_args.kwargs
                self.assertEqual(len(opts['filetypes']), 5)
                if last:
                    self.assertEqual(opts['initialfile'], 'previous.png')
                    self.assertEqual(opts['initialdir'], '/tmp/photos')
                else:
                    self.assertNotIn('initialfile', opts)

    def test_export_image_cancel_does_not_write(self):
        for result in (None, ''):
            with self.subTest(result=result):
                c = self.controller()
                c.lastImageFileName = None
                c.image = Mock()
                with patch('display.asksaveasfilename', return_value=result):
                    c.exportImage()
                c.image.save.assert_not_called()

    def test_navigation_calls_correct_indices(self):
        c = self.controller()
        c.prior()
        c.next()
        c.home()
        c.end()
        self.assertEqual([call.args[0] for call in c.setDisplayElement.call_args_list], [0, 2, 0, 2])

    def test_delete_and_move_menus_only_created_once(self):
        c = self.controller()
        for name in ('deleteParentMenu', 'moveUpParentMenu', 'moveDownParentMenu'):
            setattr(c, name, None)
        menu = Mock()
        c.addDeleteMenu(menu)
        c.addMoveUpMenu(menu)
        c.addMoveDownMenu(menu)
        self.assertEqual(menu.add_command.call_count, 4)
        c.addDeleteMenu(menu)
        c.addMoveUpMenu(menu)
        c.addMoveDownMenu(menu)
        self.assertEqual(menu.add_command.call_count, 4)


if __name__ == '__main__':
    unittest.main()
