"""Headless tests of controller palette, list rendering and element selection."""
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
from global_vars import Vars


class ControllerPaletteListTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.animate = False
        c.editMode = False
        c.setEditMode = Mock()
        c.displayIndex = 0
        c.displayElements = []
        c.paint = Mock()
        c.updateFromDisplayElement = Mock()
        c.updateListBox = Mock()
        return c

    def test_select_element_clamps_and_updates(self):
        c = self.controller()
        c.displayElements = [Mock(), Mock(), Mock()]
        for requested, expected in [(-10, 0), (99, 2), (1, 1)]:
            with self.subTest(requested=requested):
                c.setDisplayElement(requested)
                self.assertEqual(c.displayIndex, expected)
        self.assertEqual(c.updateFromDisplayElement.call_count, 3)
        self.assertEqual(c.updateListBox.call_count, 3)
        self.assertEqual(c.paint.call_count, 3)

    def test_select_element_while_animating_does_not_paint(self):
        c = self.controller()
        c.displayElements = [Mock()]
        c.animate = True
        c.setDisplayElement(0)
        c.paint.assert_not_called()

    def test_update_listbox_creates_buttons_and_captures_indices(self):
        c = self.controller()
        c.displayElements = [Mock(), Mock(), Mock()]
        c.displayIndex = 2
        c.canvas = {'width': 128}
        old = [Mock(), Mock()]
        c.listbox = Mock()
        c.listbox.buttons.winfo_children.return_value = old
        c.updateListBox = types.MethodType(Display.updateListBox, c)
        c.setDisplayElementUpdateUndo = Mock()
        c.updateListBox()
        for child in old:
            child.destroy.assert_called_once()
        for idx, element in enumerate(c.displayElements):
            element.getButton.assert_called_once_with(c.listbox.buttons, 128, 68)
            button = element.getButton.return_value
            button.pack.assert_called_once()
            callback = button.config.call_args.kwargs['command']
            callback()
            c.setDisplayElementUpdateUndo.assert_called_with(idx)
        c.listbox.scroll_to.assert_called_once_with(2)

    def test_update_listbox_without_widget(self):
        c = self.controller()
        c.listbox = None
        Display.updateListBox(c)

    def test_palette_grid_generates_all_cells(self):
        c = self.controller()
        c.canvas = Mock()
        c.canvas.winfo_width.return_value = 20
        c.canvas.winfo_height.return_value = 10
        c.numPixelsX = 2
        c.numPixelsY = 2
        with patch('display.hsvPaletteColor', return_value='#112233') as palette:
            c.palette(Vars.FOREGROUND, 20, (0, 1), (0, 1))
        self.assertTrue(c.grabForegroundFromPalette)
        self.assertEqual(c.grabFromPaletteHValue, 20)
        self.assertEqual(c.canvas.create_rectangle.call_count, 4)
        self.assertEqual(palette.call_count, 4)

    def test_palette_background_and_too_small_canvas(self):
        c = self.controller()
        c.canvas = Mock()
        c.canvas.winfo_width.return_value = 1
        c.canvas.winfo_height.return_value = 1
        c.numPixelsX = 8
        c.numPixelsY = 8
        c.palette(Vars.BACKGROUND, 0, (0, 1), (0, 1))
        self.assertTrue(c.grabBackgroundFromPalette)
        c.canvas.create_rectangle.assert_not_called()

    def test_color_menu_constructed_only_once(self):
        c = self.controller()
        c.colorMenu = None
        c.foregroundColor = '#ffffff'
        c.backgroundColor = '#000000'
        c.setForegroundColor = Mock()
        c.setBackgroundColor = Mock()
        with patch('display.Menu') as menu:
            first = c.getColorMenu(Mock())
            second = c.getColorMenu(Mock())
        self.assertIs(first, second)
        menu.assert_called_once()
        self.assertEqual(first.add_command.call_count, 5)
        c.setForegroundColor.assert_called_once_with('#ffffff')
        c.setBackgroundColor.assert_called_once_with('#000000')
