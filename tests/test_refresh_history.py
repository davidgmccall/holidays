"""Refresh ordering and structural history cursor regression tests."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call

from display import Display
from global_vars import Vars
import undo_history


class RefreshHistoryTests(unittest.TestCase):
    def test_refresh_respects_playback(self):
        for animate in (True, False):
            with self.subTest(animate=animate):
                controller = Mock()
                controller.animate = animate
                Display._refreshPlaylist(controller)
                expected = [call.updateListBox()]
                if not animate:
                    expected.append(call.paint())
                self.assertEqual(controller.mock_calls, expected)

    def test_structural_move_selects_before_advancing_cursor(self):
        for direction, playlist, target, cursor in (
            ('UNDO', ['b', 'a'], 0, 0),
            ('REDO', ['a', 'b'], 1, 2),
        ):
            with self.subTest(direction=direction):
                c = SimpleNamespace(displayElements=playlist, undosIndex=1,
                    undos=[None, (0, Vars.UNDO_MOVE, 1), None])
                observed = []
                c.setDisplayElement = lambda index: observed.append((index, c.undosIndex))
                undo_history.apply(c, direction)
                self.assertEqual(observed, [(target, 1)])
                self.assertEqual(c.undosIndex, cursor)
                self.assertEqual(c.displayElements[target], 'a')
