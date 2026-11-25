"""Menu availability and controller state regression tests."""
import unittest
from unittest.mock import Mock, patch
from display import Display


class MenuBranches(unittest.TestCase):
    def test_unavailable_sampling_options_are_omitted(self):
        for kind in ('Image', 'Video'):
            with self.subTest(kind=kind), patch('display.Menu') as factory, patch.multiple('display.Image', LANCZOS=None, BICUBIC=None, BILINEAR=None, NEAREST=None):
                controller = Display.__new__(Display)
                setattr(controller, 'new' + kind + 'ParentMenu', None)
                parent = Mock()
                getattr(controller, 'addNew' + kind + 'Menu')(parent)
                factory.return_value.add_command.assert_not_called()
                parent.add_cascade.assert_called_once()

    def test_enter_edit_mode_while_already_paused(self):
        controller = Display.__new__(Display)
        controller.editMode = False
        controller.animate = False
        controller.autoSunSetRise = False
        controller.setAnimation = Mock()
        controller.setAutoSunSetRise = Mock()
        controller.setEditMode = Mock()
        controller.paint = Mock()
        controller.toggleEditMode()
        controller.setAnimation.assert_not_called()
        controller.setAutoSunSetRise.assert_not_called()
        controller.setEditMode.assert_called_once_with(True)
        controller.paint.assert_called_once_with(force=True)

    def test_replacement_menu_omits_unavailable_sampling_options(self):
        controller = Display.__new__(Display)
        controller.imageMenu = None
        controller.toolIndex = Mock()
        main, replacement = Mock(), Mock()
        with patch('display.Menu', side_effect=[main, replacement]), patch.multiple('display.Image', LANCZOS=None, BICUBIC=None, BILINEAR=None, NEAREST=None):
            self.assertIs(controller.getImageMenu(Mock()), main)
        replacement.add_command.assert_not_called()
        main.add_command.assert_any_call(label='Export Image', command=controller.exportImage)
        self.assertIs(controller.getImageMenu(Mock()), main)
