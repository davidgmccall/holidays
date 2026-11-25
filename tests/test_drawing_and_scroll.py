import io
import unittest
from unittest.mock import Mock, patch
from PIL import Image
from global_vars import Vars
from element.display import DisplayElement
from transition.scroller import Scroller
from controller_fixtures import shape_controller

class DrawingAndScrollTests(unittest.TestCase):
    def controller(self):
        obj = shape_controller()
        obj.editMode = True
        obj.animate = False
        obj.inSaveUndo = True
        obj.cancelUndo = False
        obj.numPixelsX = obj.numPixelsY = 12
        return obj

    def test_rotate_and_clipboard(self):
        obj = self.controller()
        obj.image.putpixel((1, 2), (255, 0, 0))
        obj.rotateImage(180)
        self.assertEqual(obj.image.getpixel((10, 9)), (255, 0, 0))
        obj.startSelectionX, obj.endSelectionX = 11, 9
        obj.startSelectionY, obj.endSelectionY = 10, 8
        obj.pasteParentMenu = Mock()
        obj.copy(erase=True)
        self.assertEqual(obj.copyImage.getpixel((1, 1)), (255, 0, 0))
        self.assertEqual(obj.image.getpixel((10, 9)), (0, 0, 255))
        obj.startSelectionX = obj.endSelectionX = 0
        obj.startSelectionY = obj.endSelectionY = 0
        obj.paste()
        self.assertEqual(obj.image.getpixel((1, 1)), (255, 0, 0))
        obj.copy(erase=False)
        self.assertTrue(obj.cancelUndo)
        obj.copyImage = None
        before = obj.image.tobytes()
        obj.paste()
        self.assertEqual(obj.image.tobytes(), before)

    def test_rotate_empty_crop_preserves_background(self):
        obj = self.controller()
        obj.applyToCurrentDisplayElement = Mock()
        obj.rotateImage(90)
        transform = obj.applyToCurrentDisplayElement.call_args.args[0]
        result = transform(Image.new('RGB', (0, 12)))
        self.assertEqual(result.size, (0, 12))

    def test_scroll_legacy_state_and_fallback(self):
        t = Scroller(steps=4, useOther=True, xstep=0, ystep=0)
        state = t.__getstate__()
        t.__setstate__(state[:7] + state[8:])
        self.assertEqual((t.xstep, t.ystep), (0, 0))
        t.useOther = True
        with patch.object(Vars, 'EDITMODE', False), patch.object(Vars, 'DISPLAY_X_WIDTH', 4), patch.object(Vars, 'DISPLAY_Y_HEIGHT', 4):
            actual = t.display(Image.new('RGB', (3, 3)), 3, 3, Image.new('RGB', (2, 2), 'red'))
            self.assertEqual(actual.tobytes(), Image.new('RGB', (3, 3), 'red').tobytes())
            actual = t.display(Image.new('RGBA', (4, 4)), 4, 4, Image.new('RGBA', (4, 4), 'red'))
            self.assertEqual(actual.getpixel((0, 0)), (0, 0, 0, 0))

    def test_base_optional_interface(self):
        e = DisplayElement(data='original')
        for name in ('setForegroundColor', 'setBackgroundColor', 'setText', 'setAdjYText', 'setAdjHeightText'):
            getattr(e, name)(1)
        self.assertEqual(e.data, 'original')
        self.assertIsNone(e.getImage())
        self.assertIsNone(e.display(None))
        e.setTransInDuration(23)
        e.setTransOutDuration(24)
        e.setTransInSteps(3)
        e.setTransOutSteps(4)
        e.setTransInUseOther(True)
        e.setTransOutUseOther(True)
        self.assertEqual((e.transIn.duration, e.transOut.duration, e.transIn.steps, e.transOut.steps), (23, 24, 3, 4))
        self.assertTrue(e.transIn.useOther and e.transOut.useOther)
        f = io.BytesIO()
        e.dumpJson(f)
        self.assertEqual(f.getvalue(), b'{}')

    def test_copy_without_paste_menu(self):
        obj = self.controller()
        obj.pasteParentMenu = None
        obj.startSelectionX = obj.endSelectionX = 1
        obj.startSelectionY = obj.endSelectionY = 2
        obj.image.putpixel((1, 2), (255, 0, 0))
        obj.copy()
        self.assertEqual(obj.copyImage.size, (1, 1))
        self.assertEqual(obj.copyImage.getpixel((0, 0)), (255, 0, 0))
        self.assertTrue(obj.cancelUndo)
