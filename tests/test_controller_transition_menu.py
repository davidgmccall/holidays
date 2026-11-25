"""Headless regression tests for transition menu wiring and neighboring elements."""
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

import display
from display import Display


class MenuStub:
    def __init__(self, parent=None):
        self.parent = parent
        self.items = []

    def __getattr__(self, name):
        if name.startswith('add_'):
            def add(**kwargs):
                self.items.append((name, kwargs))
            return add
        raise AttributeError(name)


from controller_fixtures import transition_controller


class TransitionMenuCoverage(unittest.TestCase):
    def controller(self):
        return transition_controller()

    def test_transition_menu_builds_both_directions_and_reuses_menu(self):
        obj = self.controller()
        with patch.object(display, 'Menu', MenuStub):
            menu = obj.getTransitionsMenu('parent')
            self.assertIs(obj.getTransitionsMenu('another'), menu)
        self.assertEqual([item[1]['label'] for item in menu.items], ['In', 'Out'])
        self.assertEqual([item[1].get('label') for item in obj.transInMenu.items[:4]],
                         ['Speed: 100 ms', 'Steps: 4', 'With Previous', None])
        self.assertEqual(obj.transOutMenu.items[2][1]['label'], 'With Next')
        self.assertEqual(len(obj.transInMenu.items), 4 + len(display.transIns))
        self.assertEqual(len(obj.transOutMenu.items), 4 + len(display.transOuts))
        for item in obj.transInMenu.items[4:]:
            item[1]['command']()
        for item in obj.transOutMenu.items[4:]:
            item[1]['command']()
        self.assertEqual(obj.setTransIn.call_count, len(display.transIns))
        self.assertEqual(obj.setTransOut.call_count, len(display.transOuts))
        obj.setTransIn.assert_called_with('in')
        obj.setTransOut.assert_called_with('out')

    def test_transition_use_other_updates_neighbor_and_restores_index(self):
        for direction in ('In', 'Out'):
            for enabled in (True, False):
                for animated in (True, False):
                    with self.subTest(direction=direction, enabled=enabled, animated=animated):
                        obj = self.controller()
                        obj.displayElements = [object(), object(), object()]
                        obj.displayIndex = 1
                        obj.animate = animated
                        obj.transInUseOther.get.return_value = enabled
                        obj.transOutUseOther.get.return_value = enabled
                        obj.callDisplayElementFunc = Mock()
                        obj.updateListBox = Mock()
                        obj.paint = Mock()
                        getattr(obj, 'setTrans%sUseOther' % direction)()
                        self.assertEqual(obj.displayIndex, 1)
                        self.assertEqual(obj.callDisplayElementFunc.call_count, 2 if enabled else 1)
                        self.assertEqual(obj.updateListBox.call_count, int(enabled))
                        self.assertEqual(obj.paint.call_count, int(enabled and not animated))

    def test_single_element_never_modifies_itself_as_neighbor(self):
        obj = self.controller()
        obj.displayElements = [object()]
        obj.displayIndex = 0
        obj.animate = False
        obj.callDisplayElementFunc = Mock()
        obj.updateListBox = Mock()
        obj.paint = Mock()
        obj.transInUseOther.get.return_value = True
        obj.transOutUseOther.get.return_value = True
        obj.setTransInUseOther()
        obj.setTransOutUseOther()
        self.assertEqual(obj.callDisplayElementFunc.call_count, 2)
        obj.updateListBox.assert_not_called()
        obj.paint.assert_not_called()


if __name__ == '__main__':
    unittest.main()
