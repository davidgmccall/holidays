"""Headless coverage for text/until creation and selection controls."""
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


class ElementCreationCoverageTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.animate = False
        c.setAnimation = Mock()
        c.inSaveUndo = True
        c.cancelUndo = False
        c.displayElements = [object()]
        c.displayIndex = 0
        c.root = object()
        c.fontText = '12/25'
        c.fontIndex = Mock()
        c.fontIndex.get.return_value = 0
        c.fontAntiAliasing = Mock()
        c.fontAntiAliasing.get.return_value = True
        c.wordsPerLine = Mock()
        c.wordsPerLine.get.return_value = False
        c.duration = 12
        c.getForegroundColor = Mock(return_value=(255, 0, 0))
        c.getBackgroundColor = Mock(return_value=(0, 0, 0))
        c.removeTest = Mock()
        c.setDisplayElement = Mock()
        c.delete = Mock()
        c.queryText = Mock(return_value=True)
        c.queryUntil = Mock(return_value=True)
        c.queryUntilName = Mock(return_value=True)
        c.paint = Mock()
        return c

    def test_add_text_direct_and_prompt_choices(self):
        for query, choice in ((False, None), (True, True), (True, False), (True, None)):
            with self.subTest(query=query, choice=choice):
                c = self.controller()
                with patch('display.TextDisplayElement', return_value='text') as element, \
                     patch('display.messagebox.askyesnocancel', return_value=choice):
                    c.addText(query=query)
                if query and choice is None:
                    element.assert_not_called()
                    self.assertTrue(c.cancelUndo)
                    continue
                self.assertEqual(c.displayElements[-1], 'text')
                self.assertEqual(element.call_args.kwargs['wordsPerLine'], choice if query else False)
                c.removeTest.assert_called_once()
                c.setDisplayElement.assert_called_once_with(1)
                if query:
                    c.queryText.assert_called_once()

    def test_add_text_cancelled_text_dialog(self):
        c = self.controller()
        c.queryText.return_value = False
        with patch('display.TextDisplayElement', return_value='text'), \
             patch('display.messagebox.askyesnocancel', return_value=False):
            c.addText(query=True)
        c.delete.assert_called_once()
        self.assertTrue(c.cancelUndo)
        self.assertEqual(c.displayIndex, 0)

    def test_add_until_direct_and_prompt_failures(self):
        for query, first, second in ((False, True, True), (True, True, True),
                                     (True, False, True), (True, True, False)):
            with self.subTest(query=query, first=first, second=second):
                c = self.controller()
                c.queryUntil.return_value = first
                c.queryUntilName.return_value = second
                with patch('display.UntilDisplayElement', return_value='until') as element:
                    c.addUntil(query=query)
                self.assertEqual(c.displayElements[-1], 'until')
                self.assertIsNotNone(element.call_args.kwargs['data'])
                if query and not (first and second):
                    c.delete.assert_called_once()
                    self.assertTrue(c.cancelUndo)
                    self.assertEqual(c.displayIndex, 0)
                elif query:
                    c.queryUntilName.assert_called_once()

    def test_add_until_invalid_date_falls_back(self):
        c = self.controller()
        c.fontText = 'not a date'
        with patch('display.UntilDisplayElement', return_value='until') as element:
            c.addUntil()
        self.assertIsNotNone(element.call_args.kwargs['data'])

    def test_clear_and_select_all(self):
        c = self.controller()
        c.numPixelsX, c.numPixelsY = 32, 16
        c.clearSelection()
        self.assertFalse(c.selectionOn)
        c.selectAll()
        self.assertTrue(c.selectionOn)
        self.assertEqual((c.startSelectionX, c.startSelectionY,
                          c.endSelectionX, c.endSelectionY), (0, 0, 32, 16))
        self.assertEqual(c.paint.call_count, 2)

    def test_selection_menus_only_register_once(self):
        c = self.controller()
        c.clearSelectionParentMenu = None
        c.selectAllParentMenu = None
        menu = Mock()
        c.addClearSelectionMenu(menu)
        c.addClearSelectionMenu(menu)
        c.addSelectAllMenu(menu)
        c.addSelectAllMenu(menu)
        self.assertEqual(menu.add_command.call_count, 2)


if __name__ == '__main__':
    unittest.main()
