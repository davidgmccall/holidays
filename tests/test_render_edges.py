"""Regression tests for image editing and rendering edge cases."""
import unittest
from unittest.mock import Mock, patch
from PIL import Image
from display import Display
from element import ImageDisplayElement


class RenderEdges(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.animate = False
        c.editMode = True
        c.inSaveUndo = True
        c.cancelUndo = False
        c.setAnimation = Mock()
        c.root = Mock()
        c.displayIndex = 0
        c.updateListBox = Mock()
        c.redraw = Mock()
        return c

    def test_replace_image_success_and_cancel(self):
        c = self.controller()
        element = Mock(spec=ImageDisplayElement)
        c.displayElements = [element]
        image = Image.new('RGB', (4, 4), 'red')
        c.queryImage = Mock(return_value=(True, image, 'new.png'))
        c.replaceImage()
        element.setImage.assert_called_once_with(image)
        c.redraw.assert_called_once_with(True)
        c.updateListBox.assert_called_once_with()
        c.queryImage.return_value = (False, None, None)
        c.replaceImage()
        self.assertTrue(c.cancelUndo)
        self.assertEqual(element.setImage.call_count, 1)

    def test_replace_non_image_rejected(self):
        c = self.controller()
        c.displayElements = [object()]
        c.queryImage = Mock()
        with patch('display.messagebox.showerror') as error:
            c.replaceImage()
        error.assert_called_once()
        c.queryImage.assert_not_called()
        self.assertTrue(c.cancelUndo)

    def test_rotation_centers_smaller_image(self):
        c = self.controller()
        c.numPixelsX = c.numPixelsY = 6
        c.getBackgroundColor = Mock(return_value='blue')
        c.applyToCurrentDisplayElement = Mock()
        c.rotateImage(0)
        func = c.applyToCurrentDisplayElement.call_args.args[0]
        # The controller expects a display-sized canvas; use a smaller
        # rotated result to exercise centering without changing that canvas.
        data = Image.new('RGB', (6, 6), 'white')
        with patch.object(Image.Image, 'rotate', return_value=Image.new('RGB', (2, 2), 'red')):
            result = func(data)
        self.assertEqual(result.getpixel((2, 2)), (255, 0, 0))
        self.assertEqual(result.getpixel((0, 0)), (0, 0, 255))
        self.assertEqual(data.getpixel((0, 0)), (255, 255, 255))

    def test_shift_and_fill_dispatch(self):
        c = self.controller()
        c.applyToCurrentDisplayElement = Mock()
        c.getForegroundColor = Mock(return_value='#ff0000')
        c.toolFill(0, 0)
        image = Image.new('RGB', (3, 3), 'black')
        c.applyToCurrentDisplayElement.call_args.args[0](image)
        self.assertEqual(image.getpixel((2, 2)), (255, 0, 0))
        c.shift_image(1, 0)
        self.assertTrue(c.applyToCurrentDisplayElement.call_args.kwargs['assignToData'])

    def test_paused_completed_image_resized(self):
        c = self.controller()
        c.editMode = False
        c.canvas = Mock()
        c.syncer = None
        c.autoSunSetRise = False
        c.width, c.height = 8, 6
        c.duration = 1
        c.listbox = Mock()
        c._paintCanvasImage = Mock()
        element = Mock()
        element.display.return_value = None
        element.getImage.return_value = Image.new('RGB', (2, 2), 'red')
        element.getDuration.return_value = 2
        c.displayElements = [element]
        with patch('display.should_advance_playlist', return_value=True):
            c.paint()
        self.assertEqual(c.image.size, (8, 6))
        self.assertEqual(c.image.getpixel((7, 5)), (255, 0, 0))
        self.assertEqual(c.duration, 2)
        c.listbox.scroll_to.assert_called_once_with(0)
        c._paintCanvasImage.assert_called_once_with()

    def test_transition_menu_updates_labels_and_element(self):
        import display
        from types import SimpleNamespace
        for direction, transitions in [('In', display.transIns), ('Out', display.transOuts)]:
            with self.subTest(direction=direction):
                c = self.controller()
                prefix = 'trans' + direction
                for suffix in ('Index', 'UseOther', 'Menu'):
                    setattr(c, prefix + suffix, Mock())
                c.callDisplayElementFunc = Mock()
                transition = SimpleNamespace(name=transitions[-1].name,
                                             duration=123, steps=7, useOther=True)
                getattr(c, 'setTrans' + direction)(transition)
                getattr(c, prefix + 'Index').set.assert_called_once_with(len(transitions)-1)
                self.assertEqual(getattr(c, prefix + 'Duration'), 123)
                self.assertEqual(getattr(c, prefix + 'Steps'), 7)
                getattr(c, prefix + 'UseOther').set.assert_called_once_with(True)
                menu = getattr(c, prefix + 'Menu')
                menu.entryconfigure.assert_any_call(1, label='Speed: 123 ms')
                menu.entryconfigure.assert_any_call(2, label='Steps: 7')
                c.callDisplayElementFunc.assert_called_once_with('setTrans' + direction, transition)

    def test_image_menu_survives_scaling_registration_failure(self):
        c = self.controller()
        c.imageMenu = None
        c.toolIndex = Mock()
        main, replacement = Mock(), Mock()
        replacement.add_command.side_effect = RuntimeError('unavailable')
        with patch('display.Menu', side_effect=[main, replacement]):
            self.assertIs(c.getImageMenu(Mock()), main)
        self.assertEqual(replacement.add_command.call_count, 4)
        main.add_command.assert_any_call(label='Export Image', command=c.exportImage)
