"""Headless regression tests for text and countdown editor dialogs."""
import os
import sys
import types
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('PUSHOVER_APP_TOKEN', '')
if 'pushover' not in sys.modules:
    try:
        import pushover
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')

from display import Display
from element import UntilDisplayElement


class ControllerTextDialogCoverageTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.root = Mock()
        c.animate = False
        c.setAnimation = Mock()
        c.fontText = 'Original'
        c.setFontText = Mock()
        c.callDisplayElementFunc = Mock()
        c.displayElements = [Mock()]
        c.displayIndex = 0
        c.setUntilParentMenu = None
        c.setUntilMenuIndex = None
        c.setUntilNameMenuIndex = None
        return c

    def test_query_text_accepts_new_value(self):
        c = self.controller()
        with patch('display.TextDialog', return_value=Mock(text='Hello')) as dialog:
            self.assertTrue(c.queryText())
        c.setFontText.assert_called_once_with('Hello')
        self.assertEqual(dialog.call_args.kwargs['text'], 'Original')
        c.setAnimation.assert_any_call(False)

    def test_query_text_rejects_empty_or_cancelled(self):
        for value in ('', None):
            with self.subTest(value=value):
                c = self.controller()
                with patch('display.TextDialog', return_value=Mock(text=value)):
                    self.assertFalse(c.queryText())
                c.setFontText.assert_not_called()

    def test_query_until_accepts_valid_month_day(self):
        c = self.controller()
        with patch('display.TextDialog', return_value=Mock(text=' 12/25 ')):
            self.assertTrue(c.queryUntil())
        c.callDisplayElementFunc.assert_called_once_with('setDate', '12/25')

    def test_query_until_accepts_leap_day_without_warning(self):
        import warnings
        c = self.controller()
        with patch('display.TextDialog', return_value=Mock(text='02/29')):
            with warnings.catch_warnings():
                warnings.simplefilter('error', DeprecationWarning)
                self.assertTrue(c.queryUntil())
        c.callDisplayElementFunc.assert_called_once_with('setDate', '02/29')

    def test_query_until_rejects_invalid_leap_day(self):
        c = self.controller()
        with patch('display.TextDialog', return_value=Mock(text='02/30')), patch('display.messagebox.showerror') as error:
            self.assertFalse(c.queryUntil())
        error.assert_called_once()
        c.callDisplayElementFunc.assert_not_called()

    def test_query_until_rejects_invalid_date(self):
        c = self.controller()
        with patch('display.TextDialog', return_value=Mock(text='13/44')), patch('display.messagebox.showerror') as error:
            self.assertFalse(c.queryUntil())
        error.assert_called_once()
        c.callDisplayElementFunc.assert_not_called()

    def test_query_until_cancel_does_not_update(self):
        c = self.controller()
        with patch('display.TextDialog', return_value=Mock(text=None)):
            self.assertFalse(c.queryUntil())
        c.callDisplayElementFunc.assert_not_called()

    def test_query_until_updates_menu_label(self):
        c = self.controller()
        c.setUntilParentMenu = Mock()
        c.setUntilMenuIndex = 4
        with patch('display.TextDialog', return_value=Mock(text='12/31')):
            self.assertTrue(c.queryUntil())
        c.setUntilParentMenu.entryconfigure.assert_called_once_with(4, label='Holiday Date: 12/31')

    def test_query_until_name_accepts_trimmed_value(self):
        c = self.controller()
        with patch('display.TextDialog', return_value=Mock(text=' Christmas ')):
            self.assertTrue(c.queryUntilName())
        c.callDisplayElementFunc.assert_called_once_with('setHolidayName', 'Christmas')

    def test_query_until_name_rejects_blank(self):
        c = self.controller()
        with patch('display.TextDialog', return_value=Mock(text='  ')), patch('display.messagebox.showerror') as error:
            self.assertFalse(c.queryUntilName())
        error.assert_called_once()
        c.callDisplayElementFunc.assert_not_called()

    def test_query_until_name_cancel(self):
        c = self.controller()
        with patch('display.TextDialog', return_value=Mock(text=None)):
            self.assertFalse(c.queryUntilName())
        c.callDisplayElementFunc.assert_not_called()

    def test_query_until_name_updates_menu(self):
        c = self.controller()
        c.setUntilParentMenu = Mock()
        c.setUntilNameMenuIndex = 5
        with patch('display.TextDialog', return_value=Mock(text='New Year')):
            self.assertTrue(c.queryUntilName())
        c.setUntilParentMenu.entryconfigure.assert_called_once_with(5, label='Holiday Name: New Year')

    def test_query_until_name_prefills_existing_holiday(self):
        c = self.controller()
        c.displayElements = [Mock(spec=UntilDisplayElement, holidayName='Halloween')]
        with patch('display.TextDialog', return_value=Mock(text=None)) as dialog:
            c.queryUntilName()
        self.assertEqual(dialog.call_args.kwargs['text'], 'Halloween')

    def test_query_text_restores_active_animation(self):
        c = self.controller()
        c.animate = True
        with patch('display.TextDialog', return_value=Mock(text=None)):
            c.queryText()
        self.assertEqual([call.args[0] for call in c.setAnimation.call_args_list], [False, True])


if __name__ == '__main__':
    unittest.main()
