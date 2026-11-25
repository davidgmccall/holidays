"""Regression tests for shared controller transition setters."""
import unittest
from unittest.mock import Mock, patch
from controller_fixtures import transition_controller

from display import Display


class SharedTransitionSetterTests(unittest.TestCase):
    def controller(self):
        obj = transition_controller()
        obj.callDisplayElementFunc = Mock()
        return obj

    def test_missing_transition_leaves_controls_unchanged(self):
        obj = self.controller()
        for direction in ('In', 'Out'):
            getattr(Display, 'setTrans' + direction)(obj, None)
            getattr(obj, 'trans' + direction + 'Index').set.assert_not_called()
        obj.callDisplayElementFunc.assert_not_called()

    def test_neighbor_dispatch_restores_index_on_failure(self):
        obj = self.controller()
        obj.displayElements = [object(), object(), object()]
        obj.displayIndex = 0
        obj.transInUseOther.get.return_value = True
        obj.callDisplayElementFunc.side_effect = [None, RuntimeError('dispatch')]
        with self.assertRaises(RuntimeError):
            obj.setTransInUseOther()
        self.assertEqual(obj.displayIndex, 0)

    def test_neighbor_wraps_and_dispatches_correct_preset(self):
        obj = self.controller()
        obj.displayElements = [object(), object(), object()]
        obj.displayIndex = 0
        obj.animate = False
        obj.updateListBox = Mock()
        obj.paint = Mock()
        obj.transInUseOther.get.return_value = True
        indices = []
        obj.callDisplayElementFunc.side_effect = lambda *args: indices.append(obj.displayIndex)
        preset = object()
        with patch('display.transOuts', [preset]):
            obj.setTransInUseOther()
        self.assertEqual(indices, [0, 2])
        obj.callDisplayElementFunc.assert_called_with('setTransOut', preset)
        self.assertEqual(obj.displayIndex, 0)
        obj.paint.assert_called_once_with()
