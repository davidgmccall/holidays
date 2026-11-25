"""Headless tests for controller playback and navigation regressions."""
import os
import sys
import types
import unittest
from unittest.mock import Mock, patch

from PIL import Image

# Optional Raspberry Pi notification dependency is not needed by these tests.
if 'pushover' not in sys.modules:
    try:
        import pushover  # noqa: F401
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')
from display import Display


class DisplayControllerCoverageTests(unittest.TestCase):
    def make_controller(self, elements, *, animate=True):
        controller = Display.__new__(Display)
        controller.width, controller.height = 12, 8
        controller.displayElements = elements
        controller.displayIndex = 0
        controller.animate = animate
        controller.editMode = False
        controller.autoSunSetRise = False
        controller.seasons = None
        controller.syncer = None
        controller.canvas = Mock()
        controller.menu = Mock()
        controller.listbox = Mock()
        controller.duration = 10
        controller.image = None
        controller.photoImage = None
        return controller

    def make_element(self, image=None):
        element = Mock()
        element.display.return_value = image
        element.getImage.return_value = Image.new('RGB', (12, 8))
        element.getDuration.return_value = 10
        return element

    @patch('display.ImageTk.PhotoImage', side_effect=lambda image: image)
    def test_finished_element_advances_only_one_playlist_item_per_paint(self, _photo):
        first = self.make_element(None)
        second = self.make_element(None)
        third_image = Image.new('RGB', (12, 8), 'blue')
        third = self.make_element(third_image)
        controller = self.make_controller([first, second, third])
        controller.paint()
        self.assertEqual(controller.displayIndex, 1)
        self.assertIsNone(controller.image)
        second.stepAnimationForward.assert_called_once_with()
        third.display.assert_not_called()
        controller.paint()
        self.assertEqual(controller.displayIndex, 2)
        self.assertIs(controller.image, third_image)

    @patch('display.ImageTk.PhotoImage', side_effect=lambda image: image)
    def test_finished_last_element_wraps_to_first(self, _photo):
        first_image = Image.new('RGB', (12, 8), 'red')
        first = self.make_element(first_image)
        last = self.make_element(None)
        controller = self.make_controller([first, last])
        controller.displayIndex = 1
        controller.paint()
        self.assertEqual(controller.displayIndex, 0)
        self.assertIs(controller.image, first_image)
        first.stepAnimationForward.assert_called_once_with()
        controller.listbox.scroll_to.assert_called_once_with(0)

    @patch('display.ImageTk.PhotoImage', side_effect=lambda image: image)
    def test_active_element_does_not_advance(self, _photo):
        image = Image.new('RGB', (12, 8), 'green')
        first = self.make_element(image)
        second = self.make_element(None)
        controller = self.make_controller([first, second])
        controller.paint()
        self.assertEqual(controller.displayIndex, 0)
        self.assertIs(controller.image, image)
        second.display.assert_not_called()
        controller.canvas.create_image.assert_called_once()

    @patch('display.ImageTk.PhotoImage', side_effect=lambda image: image)
    def test_paused_completed_element_uses_resized_static_preview(self, _photo):
        first = self.make_element(None)
        first.getImage.return_value = Image.new('RGB', (6, 4), 'yellow')
        second = self.make_element(Image.new('RGB', (12, 8)))
        controller = self.make_controller([first, second], animate=False)
        controller.paint()
        self.assertEqual(controller.displayIndex, 0)
        self.assertEqual(controller.image.size, (12, 8))
        second.display.assert_not_called()

    @patch('display.ImageTk.PhotoImage', side_effect=lambda image: image)
    def test_paused_completed_element_keeps_matching_preview(self, _photo):
        first = self.make_element(None)
        controller = self.make_controller([first], animate=False)
        controller.paint()
        self.assertIs(controller.image, first.getImage.return_value)
        controller.listbox.scroll_to.assert_called_once_with(0)

    def test_edit_mode_does_not_render_without_force(self):
        first = self.make_element(Image.new('RGB', (12, 8)))
        controller = self.make_controller([first])
        controller.editMode = True
        controller.animate = False
        with patch('display.ImageTk.PhotoImage', side_effect=lambda image: image):
            controller.paint()
            first.display.assert_not_called()
            controller.paint(force=True)
        first.display.assert_called_once_with(controller)

    def test_navigation_clamps_to_playlist_bounds(self):
        controller = self.make_controller([self.make_element(), self.make_element()])
        controller.editMode = False
        controller.updateFromDisplayElement = Mock()
        controller.updateListBox = Mock()
        controller.paint = Mock()
        controller.setDisplayElement(100)
        self.assertEqual(controller.displayIndex, 1)
        controller.setDisplayElement(-100)
        self.assertEqual(controller.displayIndex, 0)
        controller.next()
        self.assertEqual(controller.displayIndex, 1)
        controller.prior()
        self.assertEqual(controller.displayIndex, 0)
        controller.end()
        self.assertEqual(controller.displayIndex, 1)
        controller.home()
        self.assertEqual(controller.displayIndex, 0)

    def test_animation_toggle_updates_state_without_menu(self):
        controller = self.make_controller([self.make_element()], animate=False)
        controller.animationMenu = None
        controller.setAnimation(True)
        self.assertTrue(controller.animate)
        controller.setAnimation(False)
        self.assertFalse(controller.animate)


if __name__ == '__main__':
    unittest.main()
