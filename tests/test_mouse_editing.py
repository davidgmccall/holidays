"""Exercise editor mouse gestures and color picking without mapping windows."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from PIL import Image
from controller_fixtures import Display, Vars


class MouseEditingTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.editMode = True
        c.animate = False
        c.image = Image.new('RGB', (8, 8), '#123456')
        c.root = Mock()
        c.toolIndex = Mock()
        c.getForegroundColor = Mock(return_value=(255, 0, 0))
        c.getBackgroundColor = Mock(return_value=(0, 0, 0))
        for name in ('toolPoint', 'toolAdjustPoint', 'commonTools', 'toolFill',
                     'setForegroundColor', 'setBackgroundColor', 'paint'):
            setattr(c, name, Mock())
        for name in ('grabForegroundFromGrid', 'grabBackgroundFromGrid',
                     'grabForegroundFromPalette', 'grabBackgroundFromPalette'):
            setattr(c, name, False)
        c.numPixelsX = c.numPixelsY = 8
        c.grabFromPaletteHValue = 0.0
        c.grabFromPaletteSRange = (0.5, 1.0)
        c.grabFromPaletteVRange = (1.0, 0.5)
        return c

    def test_point_gestures(self):
        for tool, method, arg in (
            (Vars.TOOL_POINT, 'toolPoint', (255, 0, 0)),
            (Vars.TOOL_ERASE, 'toolPoint', (0, 0, 0)),
            (Vars.TOOL_BRIGHTEN_PIXEL, 'toolAdjustPoint', 1.1),
            (Vars.TOOL_DARKEN_PIXEL, 'toolAdjustPoint', 0.9),
        ):
            with self.subTest(tool=tool):
                c = self.controller()
                c.toolIndex.get.return_value = tool
                c.mouseClick(SimpleNamespace(x=1, y=2))
                c.mouseDragged(SimpleNamespace(x=3, y=4))
                c.mouseDragged(SimpleNamespace(x=3, y=4))
                m = getattr(c, method)
                self.assertEqual(m.call_count, 2)
                m.assert_any_call(1, 2, arg)
                m.assert_called_with(3, 4, arg)
                self.assertFalse(c.selectionOn)

    def test_color_pick_gestures(self):
        for side in ('Foreground', 'Background'):
            for source in ('Grid', 'Palette'):
                with self.subTest(side=side, source=source):
                    c = self.controller()
                    flag = 'grab' + side + 'From' + source
                    setattr(c, flag, True)
                    c.mouseClick(SimpleNamespace(x=1, y=2))
                    self.assertFalse(getattr(c, flag))
                    setter = getattr(c, 'set' + side + 'Color')
                    setter.assert_called_once()
                    if source == 'Grid':
                        setter.assert_called_with('#123456')
                        c.root.config.assert_called_with(cursor='')
                    else:
                        c.paint.assert_called_once()
                    c.toolPoint.assert_not_called()

    def test_shape_preview_and_release(self):
        c = self.controller()
        c.toolIndex.get.return_value = Vars.TOOL_BOX
        start = SimpleNamespace(x=1, y=2)
        end = SimpleNamespace(x=3, y=4)
        c.mouseClick(start)
        self.assertIsNot(c.saveImage, c.image)
        self.assertEqual(c.saveImage.tobytes(), c.image.tobytes())
        c.mouseDragged(end)
        c.commonTools.assert_called_with(end, done=False)
        # Isolate the gesture from the separately tested undo wrapper.
        Display.mouseReleased.__wrapped__.__wrapped__(c, end)
        c.commonTools.assert_called_with(end, done=True)
        self.assertIsNone(c.saveImage)
        c.toolIndex.get.return_value = Vars.TOOL_FILL
        Display.mouseReleased.__wrapped__.__wrapped__(c, end)
        c.toolFill.assert_called_once_with(3, 4)
