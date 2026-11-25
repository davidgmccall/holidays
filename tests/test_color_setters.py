"""Regression tests for controller color normalization and menu updates."""
import os
import sys
import types
import unittest
from unittest.mock import Mock, call

if 'pushover' not in sys.modules:
    try:
        import pushover
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')

from display import Display


class ColorSetterTests(unittest.TestCase):
    def controller(self, menu=None):
        controller = Display.__new__(Display)
        controller.colorMenu = menu
        controller.callDisplayElementFunc = Mock()
        return controller

    def test_both_colors_normalize_and_update_distinct_menu_entries(self):
        c = self.controller(Mock())
        c.setForegroundColor('#ffffff')
        c.setBackgroundColor('#000000')
        self.assertEqual(c.getForegroundColor(), (255, 255, 255))
        self.assertEqual(c.getBackgroundColor(), (0, 0, 0))
        self.assertFalse(hasattr(c, 'backgrounColor'))
        self.assertEqual(c.callDisplayElementFunc.call_args_list, [
            call('setForegroundColor', '#ffffff'),
            call('setBackgroundColor', '#000000')])
        self.assertEqual(c.colorMenu.entryconfigure.call_args_list, [
            call(1, foreground='#000000', activeforeground='#000000',
                 background='#ffffff', activebackground='#ffffff'),
            call(2, foreground='#FFFFFF', activeforeground='#FFFFFF',
                 background='#000000', activebackground='#000000')])

    def test_editor_sync_without_menu_or_element_mutation(self):
        c = self.controller()
        c.setForegroundColor('#123456', passToDisplayElement=False)
        c.setBackgroundColor('#abcdef', passToDisplayElement=False)
        self.assertEqual(c.getForegroundColor(), (18, 52, 86))
        self.assertEqual(c.getBackgroundColor(), (171, 205, 239))
        c.callDisplayElementFunc.assert_not_called()

    def test_swap_preserves_normalized_colors_and_callbacks(self):
        c = self.controller(Mock())
        c.setForegroundColor('#123456', False)
        c.setBackgroundColor('#abcdef', False)
        c.swapColors()
        self.assertEqual(c.getForegroundColor(), (171, 205, 239))
        self.assertEqual(c.getBackgroundColor(), (18, 52, 86))
        self.assertEqual(c.callDisplayElementFunc.call_args_list, [
            call('setForegroundColor', (171, 205, 239)),
            call('setBackgroundColor', (18, 52, 86))])
