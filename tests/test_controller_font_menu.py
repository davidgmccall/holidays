"""Headless coverage for the controller's font-menu discovery and callbacks."""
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
from global_vars import Vars


class FontMenuCoverageTests(unittest.TestCase):
    def controller(self):
        controller = Display.__new__(Display)
        controller.fontIndex = Mock()
        controller.callDisplayElementFunc = Mock()
        return controller

    def test_discover_fonts_filters_and_deduplicates(self):
        controller = self.controller()
        original_fonts = Vars.fonts
        Vars.fonts = ['/default/Default.ttf', '/usr/share/fonts/GoodSans.ttf']
        walks = [
            ('/usr/share/fonts', [], ['GoodSans.ttf', 'NewSans.ttf', 'armenianSans.ttf', 'Serif.ttf']),
            ('/home/pi/.fonts/custom', [], ['Personal.ttf', 'README', 'personal.ttf']),
            ('/home/pi/.fonts/problem-directory', [], ['Skip.ttf']),
        ]
        try:
            with patch.object(display.os, 'walk', side_effect=[walks[:1], walks[1:]]):
                controller.discoverFonts()
            self.assertEqual(Vars.fonts, [
                '/default/Default.ttf', '/usr/share/fonts/GoodSans.ttf',
                '/usr/share/fonts/NewSans.ttf',
                '/home/pi/.fonts/custom/Personal.ttf',
                '/home/pi/.fonts/custom/personal.ttf',
            ])
        finally:
            Vars.fonts = original_fonts

    def test_repeated_discovery_is_idempotent(self):
        controller = self.controller()
        with patch.object(Vars, 'fonts', []), patch.object(display.os, 'walk', return_value=[('/fonts', [], ['NewSans.ttf'])]):
            controller.discoverFonts()
            controller.discoverFonts()
            self.assertEqual(Vars.fonts, ['/fonts/NewSans.ttf'])

    def test_get_font_uses_selected_path_and_display_height(self):
        controller = self.controller()
        controller.fontIndex = Mock()
        controller.fontIndex.get.return_value = 1
        controller.numPixelsY = 64
        with patch.object(display.ImageFont, 'truetype', return_value='font') as load, patch.object(Vars, 'fonts', ['first.ttf', 'second.ttf']):
            self.assertEqual(controller.getFont(), 'font')
        load.assert_called_once_with('second.ttf', 64)


if __name__ == '__main__':
    unittest.main()
