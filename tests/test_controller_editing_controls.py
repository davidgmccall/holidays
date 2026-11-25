"""Headless controller regression tests for editing and playback controls."""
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


class ControllerEditingControlsTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.animate = False
        c.editMode = False
        c.autoSunSetRise = False
        c.animationMenu = None
        c.imageMenu = None
        c.colorMenu = None
        c.displayElements = [Mock(), Mock(), Mock()]
        c.displayIndex = 1
        c.paint = Mock()
        c.poll = Mock()
        c.setDisplayElement = Mock()
        c.setAnimation = Mock()
        c.setAutoSunSetRise = Mock()
        c.setEditMode = Mock()
        c.callDisplayElementFunc = Mock()
        c.updateListBox = Mock()
        return c

    def test_playlist_navigation_boundaries(self):
        c = self.controller()
        for method, expected in [('prior', 0), ('next', 2), ('home', 0), ('end', 2)]:
            with self.subTest(method=method):
                getattr(c, method)()
                c.setDisplayElement.assert_called_with(expected)

    def test_toggle_edit_mode_stops_other_modes(self):
        c = self.controller()
        c.animate = True
        c.autoSunSetRise = True
        c.toggleEditMode()
        c.setAnimation.assert_called_once_with(False)
        c.setAutoSunSetRise.assert_called_once_with(False)
        c.setEditMode.assert_called_once_with(True)
        c.paint.assert_called_once_with(force=True)

    def test_toggle_edit_mode_when_already_editing(self):
        c = self.controller()
        c.editMode = True
        c.toggleEditMode()
        c.setAnimation.assert_not_called()
        c.setAutoSunSetRise.assert_not_called()
        c.setEditMode.assert_called_once_with(False)

    def test_toggle_animation_exits_edit_and_sunset_modes(self):
        c = self.controller()
        c.editMode = True
        c.autoSunSetRise = True
        c.toggleAnimation()
        c.setEditMode.assert_called_once_with(False)
        c.setAutoSunSetRise.assert_called_once_with(False)
        c.setAnimation.assert_called_once_with(True)

    def test_toggle_animation_when_running(self):
        c = self.controller()
        c.animate = True
        c.toggleAnimation()
        c.setAnimation.assert_called_once_with(False)
        c.setEditMode.assert_not_called()

    def test_animation_menu_start_stop_and_poll(self):
        c = self.controller()
        c.animationMenu = Mock()
        Display.setAnimation(c, True)
        self.assertTrue(c.animate)
        c.poll.assert_called_once()
        c.animationMenu.entryconfigure.assert_any_call(1, label='Stop')
        c.animationMenu.entryconfigure.assert_any_call(2, state='disabled')
        Display.setAnimation(c, False)
        self.assertFalse(c.animate)
        c.paint.assert_called_once_with()
        c.animationMenu.entryconfigure.assert_any_call(1, label='Start')

    def test_auto_sunset_menu_and_poll(self):
        c = self.controller()
        c.animationMenu = Mock()
        Display.setAutoSunSetRise(c, True)
        c.poll.assert_called_once()
        c.animationMenu.entryconfigure.assert_called_with(5, label='Stop Auto Sunset/Sunrise')
        Display.setAutoSunSetRise(c, False)
        c.animationMenu.entryconfigure.assert_called_with(5, label='Start Auto Sunset/Sunrise')

    def test_duration_propagation_and_menu(self):
        c = self.controller()
        c.animationMenu = Mock()
        c.setDuration(1250)
        self.assertEqual(c.duration, 1250)
        c.callDisplayElementFunc.assert_called_once_with('setDuration', 1250)
        c.animationMenu.entryconfigure.assert_called_once_with(4, label='Duration: 1250 ms')
        c.callDisplayElementFunc.reset_mock()
        c.setDuration(900, passToDisplayElement=False)
        c.callDisplayElementFunc.assert_not_called()

    def test_transition_parameter_validation(self):
        c = self.controller()
        for setter in (c.setTransInDuration, c.setTransOutDuration):
            for invalid in (-1, 1.5, '3', True, None):
                with self.subTest(setter=setter.__name__, invalid=invalid):
                    with self.assertRaises(ValueError):
                        setter(invalid)
        for setter in (c.setTransInSteps, c.setTransOutSteps):
            for invalid in (1.5, '3', True, None):
                with self.subTest(setter=setter.__name__, invalid=invalid):
                    with self.assertRaises(ValueError):
                        setter(invalid)

    def test_transition_parameters_update_presets_and_menu(self):
        c = self.controller()
        c.transInMenu = Mock()
        c.transOutMenu = Mock()
        with patch('display.transIns', [Mock(), Mock()]) as ins, patch('display.transOuts', [Mock(), Mock()]) as outs:
            c.setTransInDuration(80)
            c.setTransOutDuration(90, passToDisplayElement=False)
            c.setTransInSteps(4)
            c.setTransOutSteps(5, passToDisplayElement=False)
            self.assertEqual([x.duration for x in ins], [80, 80])
            self.assertEqual([x.duration for x in outs], [90, 90])
            self.assertEqual([x.steps for x in ins], [4, 4])
            self.assertEqual([x.steps for x in outs], [5, 5])
        self.assertEqual(c.transInDuration, 80)
        self.assertEqual(c.transOutSteps, 5)
        c.callDisplayElementFunc.assert_any_call('setTransInDuration', 80)
        c.callDisplayElementFunc.assert_any_call('setTransInSteps', 4)
        self.assertEqual(c.callDisplayElementFunc.call_count, 2)
        c.transInMenu.entryconfigure.assert_any_call(1, label='Speed: 80 ms')
        c.transOutMenu.entryconfigure.assert_any_call(2, label='Steps: 5')

    def test_color_swap_and_propagation(self):
        c = self.controller()
        c.foregroundColor = (255, 0, 0)
        c.backgroundColor = (0, 0, 255)
        c.swapColors()
        self.assertEqual(c.foregroundColor, (0, 0, 255))
        self.assertEqual(c.backgroundColor, (255, 0, 0))
        c.callDisplayElementFunc.assert_any_call('setForegroundColor', (0, 0, 255))
        c.callDisplayElementFunc.assert_any_call('setBackgroundColor', (255, 0, 0))

    def test_grid_color_sampling_resets_cursor(self):
        c = self.controller()
        c.root = Mock()
        c.image = Mock()
        c.image.load.return_value = {(2, 3): (12, 34, 56)}
        c.startGridX, c.startGridY = 2, 3
        c.grabForegroundFromGrid = True
        c.grabBackgroundFromGrid = True
        c.foregroundFromGrid()
        c.backgroundFromGrid()
        self.assertFalse(c.grabForegroundFromGrid)
        self.assertFalse(c.grabBackgroundFromGrid)
        c.root.config.assert_called_with(cursor='')
        self.assertEqual(c.callDisplayElementFunc.call_count, 2)

    def test_grid_grab_cursor_only_when_enabled(self):
        c = self.controller()
        c.root = Mock()
        c.setGrabForegroundFromGrid(False)
        c.setGrabBackgroundFromGrid(False)
        c.root.config.assert_not_called()
        c.setGrabForegroundFromGrid(True)
        c.setGrabBackgroundFromGrid(True)
        self.assertEqual(c.root.config.call_count, 2)

    def test_query_color_cancel_and_accept(self):
        c = self.controller()
        getter, setter = Mock(return_value='#123456'), Mock()
        with patch('display.askcolor', side_effect=[(None, None), ((1, 2, 3), '#010203')]):
            c.queryColor(getter, setter)
            setter.assert_not_called()
            c.queryColor(getter, setter)
            setter.assert_called_once_with('#010203')


if __name__ == '__main__':
    unittest.main()
