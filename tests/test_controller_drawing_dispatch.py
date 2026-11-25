"""Headless regression coverage for editor drawing dispatch and canvas helpers."""
import os
import sys
import types
import unittest
from unittest.mock import Mock
from PIL import Image

if 'pushover' not in sys.modules:
    try:
        import pushover
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')
from display import Display
from global_vars.gvars import Vars


class DrawingDispatchTests(unittest.TestCase):
    def controller(self):
        obj = Display.__new__(Display)
        obj.toolIndex = Mock()
        obj.startGridX, obj.startGridY = 1, 2
        obj.endGridX, obj.endGridY = 5, 6
        for name in ('toolLine', 'toolBox', 'toolCircle', 'toolSelection'):
            setattr(obj, name, Mock())
        return obj

    def test_dispatches_line_box_and_circle_variants(self):
        obj = self.controller()
        cases = (
            (Vars.TOOL_LINE, 'toolLine', None),
            (Vars.TOOL_BOX, 'toolBox', False),
            (Vars.TOOL_FILLED_BOX, 'toolBox', True),
            (Vars.TOOL_CIRCLE, 'toolCircle', False),
            (Vars.TOOL_FILLED_CIRCLE, 'toolCircle', True),
        )
        for tool, method, filled in cases:
            with self.subTest(tool=tool):
                for name in ('toolLine', 'toolBox', 'toolCircle'):
                    getattr(obj, name).reset_mock()
                obj.toolIndex.get.return_value = tool
                obj.commonTools(None, done=True)
                expected = ((1, 2, 5, 6), {'done': True}) if filled is None else ((1, 2, 5, 6), {'filled': filled, 'done': True})
                getattr(obj, method).assert_called_once_with(*expected[0], **expected[1])

    def test_selection_records_bounds_and_cancel_undo(self):
        obj = self.controller()
        obj.toolIndex.get.return_value = Vars.TOOL_SELECTION
        obj.commonTools(None, done=False)
        self.assertTrue(obj.cancelUndo)
        self.assertTrue(obj.selectionOn)
        self.assertEqual((obj.startSelectionX, obj.startSelectionY, obj.endSelectionX, obj.endSelectionY), (1, 2, 5, 6))
        obj.toolSelection.assert_called_once_with(1, 2, 5, 6, done=False)

    def test_fullscreen_click_toggles_only_outside_edit_mode(self):
        obj = self.controller()
        obj.root = Mock()
        obj.menu = object()
        obj.blankMenu = object()
        obj.menuShown = True
        obj.editMode = True
        obj.fullscreenClick(None)
        self.assertTrue(obj.menuShown)
        obj.root.config.assert_not_called()
        obj.editMode = False
        obj.fullscreenClick(None)
        self.assertFalse(obj.menuShown)
        obj.root.config.assert_any_call(menu=obj.blankMenu)
        obj.root.config.assert_any_call(cursor='none')
        obj.fullscreenClick(None)
        self.assertTrue(obj.menuShown)
        obj.root.config.assert_any_call(menu=obj.menu)
        obj.root.config.assert_any_call(cursor='')

    def test_mouse_to_grid_truncates_coordinates(self):
        obj = self.controller()
        self.assertEqual(obj.mouseToGrid(types.SimpleNamespace(x=4.9, y=7.1)), (4, 7))

    def test_fill_replaces_connected_region_without_touching_other_colors(self):
        obj = self.controller()
        obj.getForegroundColor = Mock(return_value=(255, 0, 0))
        im = Image.new('RGB', (4, 4), (0, 0, 0))
        im.putpixel((3, 3), (0, 0, 255))
        obj.fill(im, 0, 0)
        self.assertEqual(im.getpixel((0, 0)), (255, 0, 0))
        self.assertEqual(im.getpixel((2, 3)), (255, 0, 0))
        self.assertEqual(im.getpixel((3, 3)), (0, 0, 255))

    def test_apply_to_current_element_preview_and_finalization(self):
        obj = self.controller()
        obj.image = Image.new('RGB', (2, 2), 'black')
        obj.displayElements = [Mock()]
        obj.displayIndex = 0
        obj.canvas = {'width': 20}
        obj.paint = Mock()
        def change(im):
            im.putpixel((0, 0), (12, 34, 56))
        obj.applyToCurrentDisplayElement(change, done=False)
        self.assertEqual(obj.image.getpixel((0, 0)), (12, 34, 56))
        obj.displayElements[0].setButtonImage.assert_not_called()
        obj.paint.assert_called_once()

    def test_color_picker_suppresses_drag_and_release(self):
        obj = self.controller()
        obj.editMode = True
        obj.animate = False
        obj.inSaveUndo = True
        obj.grabForegroundFromGrid = True
        obj.grabBackgroundFromGrid = False
        obj.grabForegroundFromPalette = False
        obj.grabBackgroundFromPalette = False
        obj.mouseToGrid = Mock()
        obj.commonTools = Mock()
        obj.mouseDragged(None)
        obj.mouseReleased(None)
        obj.mouseToGrid.assert_not_called()
        obj.commonTools.assert_not_called()

    def test_point_tool_does_not_dispatch_shape(self):
        obj = self.controller()
        obj.toolIndex.get.return_value = Vars.TOOL_POINT
        obj.commonTools(None, done=True)
        for name in ('toolLine', 'toolBox', 'toolCircle', 'toolSelection'):
            getattr(obj, name).assert_not_called()


if __name__ == '__main__':
    unittest.main()
