"""Headless regression coverage for image/video menu construction and callbacks."""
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


class ImageVideoMenuTests(unittest.TestCase):
    def controller(self):
        obj = Display.__new__(Display)
        obj.imageMenu = None
        obj.videoMenu = None
        obj.toolIndex = Mock()
        for key in ('repeatCnt', 'startIndex', 'stopIndex', 'cropTop',
                    'cropBottom', 'cropLeft', 'cropRight'):
            setattr(obj, key, Mock())
            getattr(obj, key).get.return_value = 3
        return obj

    def test_image_menu_builds_once_with_tools_and_image_commands(self):
        obj = self.controller()
        with patch.object(display, 'Menu', MenuStub):
            menu = obj.getImageMenu('parent')
            self.assertIs(menu, obj.getImageMenu('another parent'))
        self.assertEqual(menu.parent, 'parent')
        labels = [entry.get('label') for _, entry in menu.items]
        self.assertIn('Replace Image', labels)
        self.assertIn('Export Image', labels)
        self.assertIn('Enable Edit Mode', labels)
        self.assertIn('Paint Fill', labels)
        self.assertIn('Shift Up', labels)
        self.assertIn('Rotate Angle', labels)
        self.assertIn('Clear Image', labels)
        tool_entries = [entry for kind, entry in menu.items if kind == 'add_radiobutton']
        self.assertEqual([entry['value'] for entry in tool_entries], list(range(11)))
        self.assertTrue(all(entry['state'] == 'disabled' for entry in tool_entries))
        for label in ('Shift Up', 'Shift Down', 'Shift Right', 'Shift Left',
                      'Rotate Clockwise', 'Rotate Counter Clockwise',
                      'Brighten Image', 'Darken Image'):
            self.assertEqual(next(e for _, e in menu.items if e.get('label') == label)['state'], 'disabled')

    def test_image_menu_callbacks_dispatch_correct_transformations(self):
        obj = self.controller()
        obj.replaceImage = Mock()
        obj.shift_image = Mock()
        obj.rotateImage = Mock()
        obj.adjustImageColor = Mock()
        with patch.object(display, 'Menu', MenuStub):
            menu = obj.getImageMenu('parent')
        commands = {e['label']: e['command'] for _, e in menu.items if 'command' in e and 'label' in e}
        for label, expected in [('Shift Up', (0, 1)), ('Shift Down', (0, -1)),
                                ('Shift Right', (-1, 0)), ('Shift Left', (1, 0))]:
            commands[label]()
            obj.shift_image.assert_called_with(*expected)
        commands['Rotate Clockwise']()
        obj.rotateImage.assert_called_with(-90)
        commands['Rotate Counter Clockwise']()
        obj.rotateImage.assert_called_with(90)
        commands['Brighten Image']()
        obj.adjustImageColor.assert_called_with(1.1)
        commands['Darken Image']()
        obj.adjustImageColor.assert_called_with(0.9)
        replace_menu = next(e['menu'] for _, e in menu.items if e.get('label') == 'Replace Image')
        for kind, entry in replace_menu.items:
            self.assertEqual(kind, 'add_command')
            entry['command']()
            self.assertIn('sampling', obj.replaceImage.call_args.kwargs)

    def test_video_menu_displays_current_settings_and_reuses_instance(self):
        obj = self.controller()
        with patch.object(display, 'Menu', MenuStub):
            menu = obj.getVideoMenu('parent')
            self.assertIs(obj.getVideoMenu('other'), menu)
        self.assertEqual(len(menu.items), 8)
        self.assertEqual([entry['label'] for _, entry in menu.items], [
            'Repeat Count: 3', 'Start Index: 3', 'Stop Index: 3',
            'Crop Top Pixels: 3', 'Crop Bottom Pixels: 3',
            'Crop Left Pixels: 3', 'Crop Right Pixels: 3', 'Convert to Images',
        ])
        for method in ('queryRepeatCnt', 'queryStartIndex', 'queryStopIndex',
                       'queryCropTop', 'queryCropBottom', 'queryCropLeft',
                       'queryCropRight', 'convertVideoToImages'):
            with self.subTest(method=method):
                self.assertEqual(next(e['command'] for _, e in menu.items
                                      if getattr(e['command'], '__name__', None) == method).__name__, method)
