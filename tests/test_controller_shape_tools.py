"""Headless image drawing regressions for the controller's shape tools."""
import os
import sys
import types
import unittest
from global_vars.gvars import Vars
from unittest.mock import Mock

from PIL import Image

try:
    import pushover
except ImportError:
    sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')

from display import Display
from element import ImageDisplayElement


from controller_fixtures import shape_controller


class ShapeToolsTests(unittest.TestCase):
    def controller(self):
        return shape_controller()

    def test_point_and_brightness(self):
        obj = self.controller()
        obj.toolPoint(3, 4, '#ff0000')
        self.assertEqual(obj.image.getpixel((3, 4)), (255, 0, 0))
        obj.toolAdjustPoint(3, 4, 0.5)
        self.assertEqual(obj.image.getpixel((3, 4)), (127, 0, 0))
        obj.toolAdjustPoint(3, 4, 10)
        self.assertEqual(obj.image.getpixel((3, 4)), (255, 0, 0))
        self.assertEqual(obj.paint.call_count, 3)

    def test_drag_brightens_pixel(self):
        obj = self.controller()
        obj.editMode = True
        obj.animate = False
        for name in ('grabForegroundFromGrid', 'grabBackgroundFromGrid',
                     'grabForegroundFromPalette', 'grabBackgroundFromPalette'):
            setattr(obj, name, False)
        obj.toolIndex = Mock(return_value=None)
        obj.toolIndex.get.return_value = Vars.TOOL_BRIGHTEN_PIXEL
        obj.endGridX = obj.endGridY = 0
        obj.image.putpixel((2, 3), (100, 100, 100))
        obj.mouseDragged(types.SimpleNamespace(x=2, y=3))
        self.assertEqual(obj.image.getpixel((2, 3)), (110, 110, 110))

    def test_selection_is_non_destructive(self):
        obj = self.controller()
        obj.toolSelection(1, 2, 4, 5, done=True)
        self.assertEqual(obj.image.getpixel((1, 2)), (0, 0, 0))
        obj.paint.assert_called_once()

    def test_line_preview_and_commit(self):
        obj = self.controller()
        obj.toolLine(1, 1, 8, 1, done=False)
        self.assertEqual(obj.image.getpixel((4, 1)), (255, 0, 0))
        obj.toolLine(1, 2, 8, 2, done=True)
        self.assertEqual(obj.image.getpixel((4, 1)), (0, 0, 0))
        self.assertEqual(obj.image.getpixel((4, 2)), (255, 0, 0))
        obj.saveImage = None
        obj.toolLine(1, 3, 8, 3, done=True)
        self.assertEqual(obj.image.getpixel((4, 3)), (0, 0, 0))

    def test_box_outline_and_fill(self):
        for filled in (False, True):
            with self.subTest(filled=filled):
                obj = self.controller()
                obj.toolBox(1, 1, 6, 6, filled=filled, done=True)
                self.assertEqual(obj.image.getpixel((1, 1)), (255, 0, 0))
                self.assertEqual(obj.image.getpixel((3, 3)), (0, 0, 255) if filled else (0, 0, 0))

    def test_circle_reversed_corners_and_fill(self):
        for filled in (False, True):
            with self.subTest(filled=filled):
                obj = self.controller()
                obj.toolCircle(8, 8, 2, 2, filled=filled, done=True)
                self.assertEqual(obj.image.getpixel((5, 2)), (255, 0, 0))
                self.assertEqual(obj.image.getpixel((5, 5)), (0, 0, 255) if filled else (0, 0, 0))

    def test_image_element_commit_only_when_done(self):
        obj = self.controller()
        element = ImageDisplayElement.__new__(ImageDisplayElement)
        element.data = Image.new('RGB', (12, 12), 'black')
        element.setButtonImage = Mock()
        obj.displayElements = [element]
        obj.toolPoint(1, 1, '#ff0000')
        self.assertEqual(element.data.getpixel((1, 1)), (255, 0, 0))
        element.setButtonImage.assert_called_once_with(120, 48)
        obj.saveImage = Image.new('RGB', (12, 12), 'black')
        obj.toolLine(2, 2, 7, 2, done=False)
        self.assertEqual(element.data.getpixel((4, 2)), (0, 0, 0))
        obj.toolLine(2, 2, 7, 2, done=True)
        self.assertEqual(element.data.getpixel((4, 2)), (255, 0, 0))

    def test_assignment_path_for_image_and_element(self):
        obj = self.controller()
        element = ImageDisplayElement.__new__(ImageDisplayElement)
        element.data = Image.new('RGB', (12, 12), 'black')
        element.setButtonImage = Mock()
        obj.displayElements = [element]
        def invert(image):
            return Image.new('RGB', image.size, 'white')
        obj.applyToCurrentDisplayElement(invert, assignToData=True)
        self.assertEqual(obj.image.getpixel((0, 0)), (255, 255, 255))
        self.assertEqual(element.data.getpixel((0, 0)), (255, 255, 255))
        element.setButtonImage.assert_called_once()


if __name__ == '__main__':
    unittest.main()
