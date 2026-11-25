"""Headless regression tests for scheduling and undo history."""
import os
import sys
import types
import time
from datetime import datetime, timedelta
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


from controller_fixtures import scheduling_controller


class ControllerMoreCoverageTests(unittest.TestCase):
    def controller(self):
        return scheduling_controller()

    def test_poll_schedules_animation_with_minimum_delay(self):
        c = self.controller()
        c.animate = True
        c.job = 'old'
        c.poll()
        c.root.after_cancel.assert_called_once_with('old')
        c.redraw.assert_called_once_with()
        c.root.after.assert_called_once_with(25, c.poll)

    def test_poll_schedules_sunset_check_when_paused(self):
        c = self.controller()
        c.autoSunSetRise = True
        # A real seasons object enables the production restart/file-reload checks.
        # This test only verifies the paused scheduling branch.
        c.seasons = None
        c.poll()
        c.root.after.assert_called_once_with(15000, c.poll)
        c.redraw.assert_not_called()

    def test_poll_idle_does_not_schedule(self):
        c = self.controller()
        c.poll()
        c.root.after.assert_not_called()
        c.redraw.assert_not_called()

    def test_append_undo_truncates_redo_history(self):
        c = self.controller()
        c.undos = [(0, Vars.UNDO_CHANGE, 'old'), (0, Vars.UNDO_CHANGE, 'future')]
        c.undosIndex = 0
        c.appendUndo((0, Vars.UNDO_CHANGE, 'new'))
        self.assertEqual([item[2] for item in c.undos], ['old', 'new'])
        self.assertEqual(c.undosIndex, 1)

    def test_clear_undos_starts_with_current_element(self):
        c = self.controller()
        c.clearUndos()
        self.assertEqual(len(c.undos), 1)
        self.assertEqual(c.undos[0], (0, Vars.UNDO_CHANGE, 'original'))
        self.assertEqual(c.undosIndex, 0)

    def test_apply_change_history_restores_snapshot(self):
        c = self.controller()
        c.undos = [(1, Vars.UNDO_CHANGE, 'snapshot')]
        c.undosIndex = 0
        c._Display__do()
        self.assertEqual(c.displayElements[1], 'snapshot')
        c.setDisplayElement.assert_called_once_with(1)

    def test_undo_insert_removes_element(self):
        c = self.controller()
        c.undos = [(1, Vars.UNDO_INSERT, 'second')]
        c.undosIndex = 0
        c._Display__do('UNDO')
        self.assertEqual(c.displayElements, ['original'])
        c.setDisplayElement.assert_called_once_with(0)

    def test_redo_insert_restores_element(self):
        c = self.controller()
        c.displayElements = ['original']
        c.undos = [(1, Vars.UNDO_INSERT, 'second')]
        c.undosIndex = 0
        c._Display__do('REDO')
        self.assertEqual(c.displayElements, ['original', 'second'])

    def test_undo_delete_restores_element(self):
        c = self.controller()
        c.displayElements = ['original']
        c.undos = [(1, Vars.UNDO_DELETE, 'second')]
        c.undosIndex = 0
        c._Display__do('UNDO')
        self.assertEqual(c.displayElements, ['original', 'second'])

    def test_redo_delete_removes_element(self):
        c = self.controller()
        c.undos = [(1, Vars.UNDO_DELETE, 'second')]
        c.undosIndex = 0
        c._Display__do('REDO')
        self.assertEqual(c.displayElements, ['original'])

    def test_move_history_swaps_elements_in_both_directions(self):
        for direction in ('UNDO', 'REDO'):
            with self.subTest(direction=direction):
                c = self.controller()
                c.undos = [(0, Vars.UNDO_MOVE, 1)]
                c.undosIndex = 0
                c._Display__do(direction)
                self.assertEqual(c.displayElements, ['second', 'original'])
                self.assertEqual(c.displayIndex, 0 if direction == 'UNDO' else 1)


if __name__ == '__main__':
    unittest.main()
