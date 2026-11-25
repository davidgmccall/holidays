"""Controller lifecycle and menu edge cases without real GUI windows."""
import unittest
from unittest.mock import Mock, patch, call
from display import Display, undoable
from global_vars import Vars


class ControllerEdges(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.root = Mock()
        return c

    def test_shutdown_cancels_jobs_and_stops_sync_once(self):
        c = self.controller()
        c.job = 'poll'
        c._shutdown_check_job = 'shutdown'
        c.syncer = Mock()
        c.quit()
        c.quit()
        self.assertEqual(c.root.after_cancel.call_args_list,
                         [call('shutdown'), call('poll')])
        c.syncer.stop.assert_called_once_with()
        c.root.quit.assert_called_once_with()
        self.assertIsNone(c.job)
        self.assertIsNone(c._shutdown_check_job)

    def test_shutdown_check_reschedules_or_quits(self):
        c = self.controller()
        c.quit = Mock()
        c._shutdown_requested = False
        c._checkShutdown()
        c.root.after.assert_called_once_with(100, c._checkShutdown)
        c._requestShutdown(None, None)
        c._checkShutdown()
        c.quit.assert_called_once_with()
        self.assertIsNone(c._shutdown_check_job)

    def test_signal_toggles_animation(self):
        c = self.controller()
        c.toggleAnimation = Mock()
        c.signalAnimateToggle()
        c.toggleAnimation.assert_called_once_with()

    def test_scaling_menu_registration_failure_isolated(self):
        for kind in ('Image', 'Video'):
            with self.subTest(kind=kind), patch('display.Menu') as factory:
                c = self.controller()
                setattr(c, 'new' + kind + 'ParentMenu', None)
                parent = Mock()
                submenu = factory.return_value
                submenu.add_command.side_effect = RuntimeError('unavailable')
                method = getattr(c, 'addNew' + kind + 'Menu')
                method(parent)
                method(parent)
                self.assertEqual(submenu.add_command.call_count, 4)
                parent.add_cascade.assert_called_once()

    def test_palette_presets(self):
        c = self.controller()
        c.palette = Mock()
        for name, hue, low in [('reds', 0, .75), ('oranges', 20, .5),
                               ('yellows', 45, .75), ('greens', 90, .5),
                               ('lightBlues', 180, .5), ('blues', 230, .5),
                               ('violets', 280, .5)]:
            with self.subTest(name=name):
                getattr(c, name + 'Palette')(Vars.FOREGROUND)
                c.palette.assert_called_with(Vars.FOREGROUND, hue / 360.,
                                             (low, 1.), (1., low))

    def test_undo_delete_records_original_element(self):
        c = self.controller()
        original = object()
        c.displayElements = [original, object()]
        c.displayIndex = 0
        c.inSaveUndo = c.cancelUndo = False
        c.appendUndo = Mock()
        @undoable
        def delete_item(controller):
            controller.displayElements.pop(0)
        delete_item(c)
        c.appendUndo.assert_called_once_with((0, Vars.UNDO_DELETE, original))
        self.assertFalse(c.inSaveUndo)

    def test_undo_recording_failure_resets_guard(self):
        c = self.controller()
        c.displayIndex = 0
        c.inSaveUndo = c.cancelUndo = False
        c.appendUndo = Mock(side_effect=RuntimeError('failed'))
        @undoable
        def add_item(controller):
            pass
        with patch('display.undo_history.snapshot', return_value=(0, None, 'item')), patch('display.print_exception') as report:
            add_item(c)
        report.assert_called_once_with()
        c.appendUndo.assert_called_once_with((0, Vars.UNDO_INSERT, 'item'))
        self.assertFalse(c.inSaveUndo)
        self.assertFalse(c.cancelUndo)
