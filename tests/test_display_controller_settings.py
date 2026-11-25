"""Headless controller tests for editing and playback settings."""
import os
import sys
import types
import unittest
from unittest.mock import Mock, patch

if 'pushover' not in sys.modules:
    try:
        import pushover  # noqa: F401
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')

from display import Display
from global_vars import Vars


class ControllerSettingsCoverageTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.displayElements = [Mock()]
        c.displayIndex = 0
        c.animationMenu = None
        c.imageMenu = None
        c.transInMenu = None
        c.transOutMenu = None
        c.editMode = False
        c.animate = False
        c.autoSunSetRise = False
        c.paint = Mock()
        c.poll = Mock()
        c.callDisplayElementFunc = Mock()
        c.setAnimation = Mock(side_effect=lambda value: setattr(c, 'animate', value))
        c.setAutoSunSetRise = Mock(side_effect=lambda value: setattr(c, 'autoSunSetRise', value))
        c.setEditMode = Mock(side_effect=lambda value: setattr(c, 'editMode', value))
        return c

    def test_toggle_animation_disables_edit_mode(self):
        c = self.controller()
        c.editMode = True
        c.toggleAnimation()
        c.setEditMode.assert_called_once_with(False)
        c.setAnimation.assert_called_once_with(True)

    def test_toggle_animation_disables_auto_sunset(self):
        c = self.controller()
        c.autoSunSetRise = True
        c.toggleAnimation()
        c.setAutoSunSetRise.assert_called_once_with(False)
        c.setAnimation.assert_called_once_with(True)

    def test_toggle_edit_mode_off_does_not_stop_playback(self):
        c = self.controller()
        c.editMode = True
        c.toggleEditMode()
        c.setAnimation.assert_not_called()
        c.setEditMode.assert_called_once_with(False)

    def test_set_animation_updates_menu_for_start_and_stop(self):
        c = self.controller()
        c.animationMenu = Mock()
        Display.setAnimation(c, True)
        self.assertTrue(c.animate)
        c.poll.assert_called_once_with()
        c.animationMenu.entryconfigure.assert_any_call(1, label='Stop')
        Display.setAnimation(c, False)
        self.assertFalse(c.animate)
        c.paint.assert_called_once_with()
        c.animationMenu.entryconfigure.assert_any_call(1, label='Start')

    def test_set_auto_sunset_updates_menu_and_poll(self):
        c = self.controller()
        c.animationMenu = Mock()
        Display.setAutoSunSetRise(c, True)
        self.assertTrue(c.autoSunSetRise)
        c.poll.assert_called_once_with()
        Display.setAutoSunSetRise(c, False)
        c.animationMenu.entryconfigure.assert_any_call(5, label='Start Auto Sunset/Sunrise')

    def test_transition_duration_rejects_invalid_values(self):
        c = self.controller()
        for value in (-1, True, 1.2, '5', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                c.setTransInDuration(value)
        c.callDisplayElementFunc.assert_not_called()

    def test_transition_steps_rejects_nonintegers(self):
        c = self.controller()
        for value in (True, 1.5, '3', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                c.setTransOutSteps(value)
        c.callDisplayElementFunc.assert_not_called()

    def test_transition_duration_and_steps_update_elements_and_menu(self):
        c = self.controller()
        c.transInMenu = Mock()
        c.transOutMenu = Mock()
        # Do not mutate shared transition presets used by other tests.
        with patch('display.transIns', [Mock()]), patch('display.transOuts', [Mock()]):
            c.setTransInDuration(125)
            c.setTransOutSteps(7)
        self.assertEqual(c.transInDuration, 125)
        self.assertEqual(c.transOutSteps, 7)
        c.callDisplayElementFunc.assert_any_call('setTransInDuration', 125)
        c.callDisplayElementFunc.assert_any_call('setTransOutSteps', 7)
        c.transInMenu.entryconfigure.assert_called_with(1, label='Speed: 125 ms')
        c.transOutMenu.entryconfigure.assert_called_with(2, label='Steps: 7')

    def test_transition_setters_can_skip_element_updates(self):
        c = self.controller()
        with patch('display.transIns', [Mock()]), patch('display.transOuts', [Mock()]):
            c.setTransOutDuration(0, passToDisplayElement=False)
            c.setTransInSteps(-2, passToDisplayElement=False)
        self.assertEqual(c.transOutDuration, 0)
        self.assertEqual(c.transInSteps, -2)
        c.callDisplayElementFunc.assert_not_called()

    def test_step_forward_and_backward_in_paused_mode(self):
        c = self.controller()
        c.stepAnimationForward()
        c.stepAnimationBackward()
        c.displayElements[0].stepAnimationForward.assert_called_once_with()
        c.displayElements[0].stepAnimationBackward.assert_called_once_with()
        self.assertEqual(c.paint.call_count, 2)

    def test_toggle_auto_sunset_inverts_current_state(self):
        c = self.controller()
        c.toggleAutoSunSetRise()
        c.setAutoSunSetRise.assert_called_once_with(True)
