"""Headless regression coverage for controller playback/edit mode coordination."""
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


def controller():
    obj = Display.__new__(Display)
    obj.editMode = False
    obj.animate = False
    obj.autoSunSetRise = False
    obj.animationMenu = Mock()
    obj.imageMenu = None
    obj.paint = Mock()
    obj.poll = Mock()
    obj.displayIndex = 0
    obj.displayElements = [Mock(), Mock()]
    obj.editFrame = Mock()
    obj.transInSave = None
    obj.transOutSave = None
    obj.updateListBox = Mock()
    return obj


class PlaybackModeTests(unittest.TestCase):
    def test_toggle_edit_mode_disables_playback_and_sun_cycle(self):
        c = controller()
        c.animate = True
        c.autoSunSetRise = True
        c.toggleEditMode()
        self.assertTrue(c.editMode)
        self.assertFalse(c.animate)
        self.assertFalse(c.autoSunSetRise)
        c.paint.assert_any_call(force=True)
        c.toggleEditMode()
        self.assertFalse(c.editMode)

    def test_toggle_animation_exits_edit_and_sun_modes(self):
        c = controller()
        c.editMode = True
        c.autoSunSetRise = True
        c.toggleAnimation()
        self.assertTrue(c.animate)
        self.assertFalse(c.editMode)
        self.assertFalse(c.autoSunSetRise)
        c.poll.assert_called()
        c.toggleAnimation()
        self.assertFalse(c.animate)
        c.paint.assert_called()

    def test_animation_menu_states_and_without_menu(self):
        c = controller()
        c.setAnimation(True)
        c.animationMenu.entryconfigure.assert_any_call(1, label='Stop')
        c.animationMenu.entryconfigure.assert_any_call(2, state='disabled')
        c.setAnimation(False)
        c.animationMenu.entryconfigure.assert_any_call(1, label='Start')
        c.animationMenu = None
        c.setAnimation(True)
        c.setAnimation(False)

    def test_auto_sun_cycle_menu_states_and_toggle(self):
        c = controller()
        c.toggleAutoSunSetRise()
        self.assertTrue(c.autoSunSetRise)
        c.animationMenu.entryconfigure.assert_any_call(5, label='Stop Auto Sunset/Sunrise')
        c.poll.assert_called()
        c.toggleAutoSunSetRise()
        self.assertFalse(c.autoSunSetRise)
        c.animationMenu.entryconfigure.assert_any_call(5, label='Start Auto Sunset/Sunrise')
        c.animationMenu = None
        c.toggleAutoSunSetRise()
        c.toggleAutoSunSetRise()

    def test_edit_mode_saves_and_restores_transitions(self):
        c = controller()
        c.imageMenu = Mock()
        c.imageMenu.index.return_value = 7
        c.imageMenu.type.side_effect = lambda i: 'separator' if i == 6 else 'command'
        original_in = c.displayElements[0].transIn
        original_out = c.displayElements[0].transOut
        with patch.object(Vars, 'EDITMODE', False):
            c.setEditMode(True)
            self.assertIs(c.transInSave, original_in)
            self.assertIs(c.transOutSave, original_out)
            c.imageMenu.entryconfigure.assert_any_call(5, state='normal')
            c.setEditMode(False)
            self.assertIs(c.displayElements[0].transIn, original_in)
            self.assertIs(c.displayElements[0].transOut, original_out)
            self.assertIsNone(c.transInSave)
            c.updateListBox.assert_called_once()
            c.imageMenu.entryconfigure.assert_any_call(7, state='disabled')

    def test_neighbor_images_wrap_and_single_element(self):
        c = controller()
        c.displayIndex = 0
        self.assertIs(c.getPrevImage(), c.displayElements[-1].getImage.return_value)
        c.displayElements[-1].getImage.assert_called_with(last=True)
        self.assertIs(c.getNextImage(), c.displayElements[1].getImage.return_value)
        c.displayElements[1].getImage.assert_called_with(first=True)
        c.displayElements = [Mock()]
        self.assertIsNone(c.getPrevImage())
        self.assertIsNone(c.getNextImage())

    def test_duration_propagation_and_menu(self):
        c = controller()
        c.callDisplayElementFunc = Mock()
        c.setDuration(1234)
        c.callDisplayElementFunc.assert_called_once_with('setDuration', 1234)
        c.animationMenu.entryconfigure.assert_any_call(4, label='Duration: 1234 ms')
        c.setDuration(500, passToDisplayElement=False)
        c.callDisplayElementFunc.assert_called_once()
        c.animationMenu = None
        c.setDuration(600)

    def test_repeated_edit_mode_preserves_original_transitions(self):
        c = controller()
        c.imageMenu = Mock()
        c.imageMenu.index.return_value = 4
        original_in = c.displayElements[0].transIn
        original_out = c.displayElements[0].transOut
        with patch.object(Vars, 'EDITMODE', False):
            c.setEditMode(True)
            c.setEditMode(True)
            self.assertIs(c.transInSave, original_in)
            c.setEditMode(False)
            c.setEditMode(False)
        self.assertIs(c.displayElements[0].transIn, original_in)
        self.assertIs(c.displayElements[0].transOut, original_out)
        c.updateListBox.assert_called_once()

    def test_existing_animation_menu_is_reused(self):
        c = controller()
        existing = c.animationMenu
        with patch('display.Menu') as factory:
            self.assertIs(c.getAnimationMenu(Mock()), existing)
        factory.assert_not_called()


if __name__ == '__main__':
    unittest.main()
