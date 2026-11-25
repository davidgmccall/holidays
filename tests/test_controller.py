"""Regression coverage for controller editing and menu edge cases."""
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
from PIL import Image, ImageOps, ImageFilter
import display
from display import Display


from controller_fixtures import editing_controller


class ControllerMore(unittest.TestCase):
    def controller(self):
        return editing_controller()

    def test_image_filters(self):
        c = self.controller()
        c.applyToCurrentDisplayElement = Mock()
        image = Image.new('RGB', (5, 5), (20, 40, 60))
        image.putpixel((0, 0), (100, 120, 140))
        for name, args, expected in [
            ('flipImageVertically', (), ImageOps.flip(image)),
            ('flipImageHorizontally', (), ImageOps.mirror(image)),
            ('adjustImageColor', (2,), image.point(lambda p: p * 2)),
            ('sharpenImage', (), image.filter(ImageFilter.SHARPEN)),
            ('smoothImage', (), image.filter(ImageFilter.SMOOTH)),
        ]:
            with self.subTest(name=name):
                getattr(c, name)(*args)
                call = c.applyToCurrentDisplayElement.call_args
                self.assertTrue(call.kwargs['assignToData'])
                self.assertEqual(call.args[0](image).tobytes(), expected.tobytes())
        c.numPixelsX = c.numPixelsY = 5
        c.getBackgroundColor = Mock(return_value='blue')
        c.clearImage()
        call = c.applyToCurrentDisplayElement.call_args
        self.assertFalse(call.kwargs['assignToData'])
        call.args[0](image)
        self.assertEqual(image.tobytes(), Image.new('RGB', image.size, 'blue').tobytes())

    def test_rotation_dialog(self):
        c = self.controller()
        c.rotateImage = Mock()
        with patch('display.NumberDialog') as dialog:
            dialog.return_value.value = None
            c.queryRotation()
            c.rotateImage.assert_not_called()
            dialog.return_value.value = 30
            c.queryRotation()
            c.rotateImage.assert_called_once_with(-30)

    def test_resize_and_redraw(self):
        c = self.controller()
        c.canvas = Mock()
        c.canvas.winfo_width.return_value = 120
        c.resize()
        c.displayElements[0].setButtonImage.assert_called_once_with(120, 48)
        c.paint.assert_called_once_with()
        c.animate = True
        c.resize()
        self.assertEqual(c.paint.call_count, 1)
        c.redraw(True)
        c.displayElements[0].stepAnimationForward.assert_not_called()
        c.redraw()
        c.displayElements[0].stepAnimationForward.assert_called_once_with()
        c.paint.assert_called_with(False)

    def test_element_dispatch_failure_and_no_argument(self):
        c = self.controller()
        element = c.displayElements[0]
        c.callDisplayElementFunc('refresh')
        element.refresh.assert_called_once_with()
        c.paint.assert_called_once_with()
        element.refresh.side_effect = ValueError('failed')
        with patch('display.print_exception') as report:
            c.callDisplayElementFunc('refresh')
        report.assert_called_once_with('refresh')
        self.assertTrue(c.cancelUndo)
        self.assertEqual(c.paint.call_count, 1)

    def test_element_dispatch_without_refresh(self):
        c = self.controller()
        c.callDisplayElementFunc('setDuration', 42, update=False)
        c.displayElements[0].setDuration.assert_called_once_with(42)
        c.paint.assert_not_called()
        c.updateListBox.assert_not_called()

    def test_font_configuration(self):
        c = self.controller()
        c.fontIndex = Mock()
        c.callDisplayElementFunc = Mock()
        with patch.object(display.Vars, 'fonts', ['a', 'b']), patch('display.print_exception') as report:
            c.setFontPath('b')
            c.fontIndex.set.assert_called_once_with(1)
            c.callDisplayElementFunc.assert_called_once_with('setFontPath', 'b')
            c.setFontPath('a', False)
            c.fontIndex.set.assert_called_with(0)
            c.setFontPath('missing')
            report.assert_called_once_with()
        c.updateTextAnimationSpeedMenu = Mock()
        c.updateFontChooserMenus = Mock()
        c.updateTextMenuLabels()
        c.updateTextAnimationSpeedMenu.assert_called_once_with()
        c.updateFontChooserMenus.assert_called_once_with()
        self.assertFalse(c.queryFont())
        c.displayIndex = -1
        self.assertFalse(c.queryFont())
        c.setAnimation.assert_not_called()

    def test_transition_getters_and_unknown_names(self):
        c = self.controller()
        incoming = SimpleNamespace(name='known', duration=0, steps=0)
        outgoing = SimpleNamespace(name='known')
        c.transInIndex = Mock()
        c.transOutIndex = Mock()
        c.transInIndex.get.return_value = c.transOutIndex.get.return_value = 0
        c.transInDuration, c.transInSteps = 50, 4
        with patch('display.transIns', [incoming]), patch('display.transOuts', [outgoing]):
            self.assertIs(c.getTransIn(), incoming)
            self.assertEqual((incoming.duration, incoming.steps), (50, 4))
            self.assertIs(c.getTransOut(), outgoing)
            c.setTransIn(SimpleNamespace(name='unknown'))
            c.setTransOut(SimpleNamespace(name='unknown'))
            c.setTransOut(None)
        c.transInIndex.set.assert_not_called()
        c.transOutIndex.set.assert_not_called()

    def test_missing_holiday_selection_and_about(self):
        c = self.controller()
        c.displayElements = []
        with patch('display.TextDialog') as dialog:
            dialog.return_value.text = None
            self.assertFalse(c.queryUntil())
            self.assertEqual(dialog.call_args.kwargs['text'], '')
            self.assertFalse(c.queryUntilName())
            self.assertEqual(dialog.call_args.kwargs['text'], 'holiday')
        with patch('display.messagebox.showinfo') as info:
            display.About()
        info.assert_called_once_with('About', 'Holiday Display')
