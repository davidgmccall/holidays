import os
import sys
import types
import unittest
from unittest.mock import Mock, patch
from PIL import ImageFont
try:
    import pushover
except ImportError:
    sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')
from dialog.font import render_preview, font_name
from element import TextDisplayElement, UntilDisplayElement
from display import Display
from global_vars import Vars


class FontPreviewTests(unittest.TestCase):
    def test_preview_isolated_for_all_text_modes(self):
        path = ImageFont.truetype('DejaVuSans.ttf', 16).path
        alternate = ImageFont.truetype('DejaVuSans-Bold.ttf', 16).path
        for element in (TextDisplayElement('Hello', fontPath=path),
                        TextDisplayElement('Hello World', fontPath=path, wordsPerLine=True),
                        UntilDisplayElement(fontPath=path, holidayName='Christmas')):
            with self.subTest(element=type(element)):
                before = element.__dict__.copy()
                with patch.object(Vars, 'DISPLAY_X_WIDTH', 56), patch.object(Vars, 'DISPLAY_Y_HEIGHT', 100):
                    image = render_preview(element, alternate)
                    self.assertEqual(image.size, (56, 100))
                    self.assertGreater(len(image.getcolors(5600)), 1)
                self.assertEqual(element.__dict__, before)
        self.assertIn('DejaVu', font_name(path))

    def test_apply_and_cancel(self):
        controller = Display.__new__(Display)
        controller.displayElements = [TextDisplayElement()]
        controller.displayIndex = 0
        controller.animate = True
        controller.root = Mock()
        controller.setAnimation = Mock()
        controller.setFontPath = Mock()
        controller.updateFontChooserMenus = Mock()
        with patch('display.FontDialog') as dialog:
            dialog.return_value.value = None
            self.assertFalse(controller.queryFont())
            controller.setFontPath.assert_not_called()
            dialog.return_value.value = Vars.fonts[1]
            self.assertTrue(controller.queryFont())
            controller.setFontPath.assert_called_once_with(Vars.fonts[1])
        controller.setAnimation.assert_called_with(True)

    def test_menu_label_matches_selected_element(self):
        controller = Display.__new__(Display)
        controller.displayElements = [UntilDisplayElement()]
        controller.displayIndex = 0
        text, until = Mock(), Mock()
        controller.fontChooserMenus = [(text, 1, TextDisplayElement), (until, 2, UntilDisplayElement)]
        controller.updateFontChooserMenus()
        text.entryconfigure.assert_called_once_with(1, label='Select Font...', state='disabled')
        self.assertEqual(until.entryconfigure.call_args.kwargs['state'], 'normal')
        self.assertTrue(until.entryconfigure.call_args.kwargs['label'].startswith('Font: '))

    def test_offset_labels_do_not_rename_font_entries(self):
        controller = Display.__new__(Display)
        controller.adjYTextParentMenu = None
        controller.adjHeightTextParentMenu = None
        menu = Mock()
        menu.index.side_effect = [6, 7]
        controller.addAdjYTextMenu(menu)
        controller.addAdjHeightTextMenu(menu)
        controller.setAdjYText(3, False)
        controller.setAdjHeightText(4, False)
        from unittest.mock import call
        self.assertEqual(menu.entryconfigure.call_args_list, [
            call(6, label='Adjust Y Offset: 3 px'),
            call(7, label='Adjust Text Height: 4 px')])
