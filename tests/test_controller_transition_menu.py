"""Headless regression tests for transition menu wiring and neighboring elements."""
import os
import sys
import types
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('PUSHOVER_APP_TOKEN', '')

import display
from display import Display


class MenuStub:
    def __init__(self, parent=None, **options):
        self.parent = parent
        self.options = options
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
        expected_groups = {
            'Basic': {'Fade In', 'Fade Out', 'Zoom In', 'Zoom Out'},
            'Scrolling': {f'{heading} {suffix}'
                          for heading in ('East', 'West', 'North', 'South', 'North East',
                                          'North West', 'South East', 'South West')
                          for suffix in ('In', 'Out')},
            'Geometric Reveals': {'Spiral In', 'Spiral Out', *display.REVEAL_NAMES},
            'Motion': set(display.MOTION_NAMES),
            'Pixel & Mosaic': {'Random', *display.PIXEL_MOSAIC_NAMES},
            'Distortion': set(display.DISTORTION_NAMES),
            'Seasonal': {'Snow', 'Autumn Leaves', 'Hearts', 'Shamrocks',
                         'Flower Petals', 'Christmas Ornaments', *display.DECORATIVE_NAMES},
        }
        for direction, submenu, presets in (('In', obj.transInMenu, display.transIns),
                                            ('Out', obj.transOutMenu, display.transOuts)):
            with self.subTest(direction=direction):
                self.assertEqual(len(submenu.items), 12)
                self.assertEqual(submenu.items[4][0], 'add_radiobutton')
                self.assertEqual(submenu.items[4][1]['label'], 'No ' + direction)
                self.assertEqual([options['label'] for _, options in submenu.items[5:]],
                                 list(expected_groups))
                radio_items = [submenu.items[4]]
                for kind, options in submenu.items[5:]:
                    self.assertEqual(kind, 'add_cascade')
                    group = options['menu']
                    self.assertIs(group.parent, submenu)
                    self.assertEqual(group.options, {'tearoff': False})
                    self.assertEqual({entry['label'] for _, entry in group.items},
                                     expected_groups[options['label']] & {p.name for p in presets})
                    radio_items.extend(group.items)
                self.assertEqual(len(radio_items), len(presets))
                self.assertEqual(sorted(entry['value'] for _, entry in radio_items),
                                 sorted(p.name for p in presets))
                for kind, entry in radio_items:
                    self.assertEqual(kind, 'add_radiobutton')
                    self.assertIs(entry['variable'], getattr(obj, 'trans' + direction + 'Name'))
                    self.assertEqual(entry['label'], entry['value'])
                    entry['command']()
                setter = getattr(obj, 'setTrans' + direction)
                self.assertEqual(setter.call_count, len(presets))
                setter.assert_called_with(direction.lower())

    def test_unclassified_transition_is_visible_and_empty_groups_are_omitted(self):
        obj = self.controller()
        custom = [display.Transition(name='No In'), display.Transition(name='Future Effect')]
        with patch.object(display, 'Menu', MenuStub), patch.object(display, 'transIns', custom):
            obj.getTransitionsMenu('parent')
        items = obj.transInMenu.items
        self.assertEqual(len(items), 6)
        self.assertEqual(items[5][1]['label'], 'Other Effects')
        entry = items[5][1]['menu'].items[0][1]
        self.assertEqual(entry['label'], 'Future Effect')
        self.assertEqual(entry['value'], 'Future Effect')
        entry['command']()
        obj.setTransIn.assert_called_once_with('in')

    def test_selection_uses_name_after_preset_reordering(self):
        obj = self.controller()
        obj.callDisplayElementFunc = Mock()
        for direction, presets in (('In', display.transIns), ('Out', display.transOuts)):
            with self.subTest(direction=direction):
                from copy import deepcopy
                first, second = deepcopy(presets[1:3])
                self.assertNotEqual(first.name, second.name)
                var = getattr(obj, 'trans' + direction + 'Name')
                var.get.return_value = second.name
                getter = getattr(Display, 'getTrans' + direction)
                setter = getattr(Display, 'setTrans' + direction)
                with patch.object(display, 'trans' + direction + 's', [first, second]):
                    self.assertIs(getter(obj), second)
                with patch.object(display, 'trans' + direction + 's', [second, first]):
                    self.assertIs(getter(obj), second)
                    setter(obj, second, passToDisplayElement=False)
                var.set.assert_called_with(second.name)
                setter(obj, None)
                setter(obj, display.Transition(name='Unknown Effect'))
                var.set.assert_called_once_with(second.name)
        obj.callDisplayElementFunc.assert_not_called()

    def test_selection_synchronizes_controls_and_dispatch(self):
        from copy import deepcopy
        obj = self.controller()
        obj.callDisplayElementFunc = Mock()
        for direction, presets in (('In', display.transIns), ('Out', display.transOuts)):
            transition = deepcopy(presets[1])
            transition.duration, transition.steps, transition.useOther = 33, 9, True
            menu = Mock()
            setattr(obj, 'trans' + direction + 'Menu', menu)
            getattr(Display, 'setTrans' + direction)(obj, transition)
            getattr(obj, 'trans' + direction + 'Name').set.assert_called_with(transition.name)
            getattr(obj, 'trans' + direction + 'UseOther').set.assert_called_with(True)
            self.assertEqual(getattr(obj, 'trans' + direction + 'Duration'), 33)
            self.assertEqual(getattr(obj, 'trans' + direction + 'Steps'), 9)
            menu.entryconfigure.assert_any_call(1, label='Speed: 33 ms')
            menu.entryconfigure.assert_any_call(2, label='Steps: 9')
            obj.callDisplayElementFunc.assert_called_with('setTrans' + direction, transition)

    def test_real_tk_radio_selection_across_categories(self):
        from tkinter import Tk, Menu
        root = Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        obj = self.controller()
        obj._initEditorVariables()
        self.assertEqual(obj.transInName.get(), 'No In')
        self.assertEqual(obj.transOutName.get(), 'No Out')
        obj.getTransitionsMenu(Menu(root))
        for direction in ('In', 'Out'):
            submenu = getattr(obj, 'trans' + direction + 'Menu')
            var = getattr(obj, 'trans' + direction + 'Name')
            setter = getattr(obj, 'setTrans' + direction)
            for category, effect in [('Basic', 'Fade ' + direction), ('Motion', 'Push'),
                                     ('Pixel & Mosaic', 'Random'), ('Pixel & Mosaic', 'Mosaic'),
                                     ('Distortion', 'Ripple'), ('Distortion', 'Kaleidoscope'),
                                     ('Seasonal', 'Snow'), ('Seasonal', 'Fireworks')]:
                group = submenu.nametowidget(submenu.entrycget(category, 'menu'))
                group.invoke(effect)
                self.assertEqual(var.get(), effect)
                self.assertEqual(group.entrycget(effect, 'value'), effect)
                setter.assert_called_with(direction.lower())
            submenu.invoke('No ' + direction)
            self.assertEqual(var.get(), 'No ' + direction)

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
