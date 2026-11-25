"""Headless coverage for synchronizing the editor with the selected element."""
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
from element import (ImageDisplayElement, TestDisplayElement,
                     TextDisplayElement, UntilDisplayElement, VideoDisplayElement)


class ElementSyncTests(unittest.TestCase):
    def controller(self, element, animate=False):
        c = Display.__new__(Display)
        c.displayElements = [element]
        c.displayIndex = 0
        c.animate = animate
        c.menu = Mock()
        c.wordsPerLine = Mock()
        c.fontAntiAliasing = Mock()
        for name in ('setFontText', 'setAdjYText', 'setAdjHeightText',
                     'setFontPath', 'setStartIndex', 'setRepeatCnt',
                     'setStopIndex', 'setMaxIndex', 'setCropTop',
                     'setCropBottom', 'setCropLeft', 'setCropRight',
                     'setCropWidth', 'setCropHeight', 'setTransIn',
                     'setTransOut', 'setForegroundColor',
                     'setBackgroundColor', 'setDuration'):
            setattr(c, name, Mock())
        return c

    def element(self, cls):
        e = Mock(spec=cls)
        for name, value in {
            'data': 'Holiday', 'wordsPerLine': True, 'adjYText': 3,
            'adjHeightText': 5, 'fontPath': 'font.ttf', 'startIndex': 2,
            'repeat': 4, 'stopIndex': 8, 'maxIndex': 10,
            'cropTop': 1, 'cropBottom': 2, 'cropLeft': 3,
            'cropRight': 4, 'videoWidth': 80, 'videoHeight': 60,
            'transIn': 'fade', 'transOut': 'scroll', 'antiAliasing': True,
            'foregroundColor': '#ffffff', 'backgroundColor': '#000000',
            'topColor': '#112233', 'bottomColor': '#445566',
        }.items():
            setattr(e, name, value)
        e.getDuration = Mock(return_value=12)
        return e

    def test_element_type_enables_only_relevant_editor(self):
        cases = (
            (VideoDisplayElement, 5),
            (ImageDisplayElement, 4),
            (TextDisplayElement, 3),
            (UntilDisplayElement, 6),
            (TestDisplayElement, None),
        )
        for cls, enabled in cases:
            with self.subTest(element=cls.__name__):
                c = self.controller(self.element(cls))
                c.updateFromDisplayElement()
                for index in (3, 4, 5, 6):
                    state = 'normal' if index == enabled else 'disabled'
                    c.menu.entryconfigure.assert_any_call(index, state=state)
                if cls is TextDisplayElement:
                    c.wordsPerLine.set.assert_called_once_with(True)
                else:
                    c.wordsPerLine.set.assert_not_called()

    def test_editor_fields_are_copied_without_modifying_element(self):
        e = self.element(VideoDisplayElement)
        c = self.controller(e)
        c.updateFromDisplayElement()
        for method, value in (
            ('setFontText', 'Holiday'), ('setAdjYText', 3),
            ('setAdjHeightText', 5), ('setFontPath', 'font.ttf'),
            ('setStartIndex', 2), ('setRepeatCnt', 4),
            ('setStopIndex', 8), ('setMaxIndex', 10),
            ('setCropTop', 1), ('setCropBottom', 2),
            ('setCropLeft', 3), ('setCropRight', 4),
            ('setCropWidth', 80), ('setCropHeight', 60),
            ('setTransIn', 'fade'), ('setTransOut', 'scroll'),
            ('setForegroundColor', '#112233'),
            ('setBackgroundColor', '#445566'),
            ('setDuration', 12),
        ):
            with self.subTest(method=method):
                getattr(c, method).assert_any_call(value, passToDisplayElement=False)
        c.fontAntiAliasing.set.assert_called_once_with(True)

    def test_animation_does_not_override_duration(self):
        e = self.element(ImageDisplayElement)
        c = self.controller(e, animate=True)
        c.updateFromDisplayElement()
        c.setDuration.assert_not_called()
        e.getDuration.assert_not_called()

    def test_missing_optional_fields_do_not_abort_editor_update(self):
        e = self.element(TextDisplayElement)
        del e.adjHeightText
        del e.fontPath
        del e.cropLeft
        c = self.controller(e)
        with patch('display.print_exception') as report:
            c.updateFromDisplayElement()
        c.setAdjHeightText.assert_called_once_with(0, passToDisplayElement=False)
        c.setFontText.assert_called_once_with('Holiday', passToDisplayElement=False)
        c.setDuration.assert_called_once_with(12, passToDisplayElement=False)
        report.assert_not_called()
        c.setFontPath.assert_not_called()
        c.setCropLeft.assert_not_called()

    def test_faulty_editor_setter_is_isolated(self):
        e = self.element(VideoDisplayElement)
        c = self.controller(e)
        c.setCropTop.side_effect = RuntimeError('widget unavailable')
        c.setTransOut.side_effect = RuntimeError('widget unavailable')
        with patch('display.print_exception') as report:
            c.updateFromDisplayElement()
        c.setCropBottom.assert_called_once_with(2, passToDisplayElement=False)
        c.setDuration.assert_called_once_with(12, passToDisplayElement=False)
        report.assert_any_call('setCropTop')
        report.assert_any_call('setTransOut')

    def test_real_text_element_skips_unsupported_video_fields(self):
        e = TextDisplayElement(data='Holiday', wordsPerLine=True)
        c = self.controller(e)
        with patch('display.print_exception') as report:
            c.updateFromDisplayElement()
        report.assert_not_called()
        c.setStartIndex.assert_not_called()
        c.setCropTop.assert_not_called()
        c.setFontText.assert_called_once_with('Holiday', passToDisplayElement=False)
        c.wordsPerLine.set.assert_called_once_with(True)
        self.assertEqual(e.data, 'Holiday')

    def test_non_string_data_does_not_update_font_text(self):
        e = self.element(TestDisplayElement)
        e.data = 42
        c = self.controller(e)
        c.updateFromDisplayElement()
        c.setFontText.assert_not_called()
        c.setDuration.assert_called_once_with(12, passToDisplayElement=False)


if __name__ == '__main__':
    unittest.main()

class DropSpeedDialogTests(unittest.TestCase):
    def test_dialog_uses_selected_speed_and_applies_only_on_accept(self):
        c = Display.__new__(Display)
        c.displayElements = [TextDisplayElement(wordsPerLine=True, animationSpeed=45)]
        c.displayIndex = 0
        c.animate = False
        c.root = Mock()
        c.setAnimation = Mock()
        c.callDisplayElementFunc = Mock()
        with patch('display.NumberDialog') as dialog:
            dialog.return_value.value = 65
            self.assertTrue(c.queryTextAnimationSpeed())
            self.assertEqual(dialog.call_args.args[1], 45)
            c.callDisplayElementFunc.assert_called_once_with('setAnimationSpeed', 65)
            c.callDisplayElementFunc.reset_mock()
            dialog.return_value.value = None
            self.assertFalse(c.queryTextAnimationSpeed())
            c.callDisplayElementFunc.assert_not_called()
            dialog.reset_mock()
            c.displayElements[0].setWordsPerLine(False)
            self.assertFalse(c.queryTextAnimationSpeed())
            dialog.assert_not_called()

    def test_menu_reflects_selected_speed_and_mode(self):
        c = Display.__new__(Display)
        c.textAnimationSpeedMenu = Mock()
        c.textAnimationSpeedIndex = 7
        c.displayElements = [TextDisplayElement(wordsPerLine=True),
                             TextDisplayElement(wordsPerLine=True, animationSpeed=100),
                             TextDisplayElement(wordsPerLine=False)]
        c.displayIndex = 0
        for speed, description in ((1, 'Very Fast'), (10, 'Fast'), (20, 'Normal'),
                                   (50, 'Slow'), (99, 'Slow'), (200, 'Very Slow')):
            c.displayElements[0].setAnimationSpeed(speed)
            c.updateTextAnimationSpeedMenu()
            c.textAnimationSpeedMenu.entryconfigure.assert_called_with(
                7, label=f'Drop Animation Speed: {speed} ms ({description})...', state='normal')
        c.displayIndex = 1
        c.updateTextAnimationSpeedMenu()
        c.textAnimationSpeedMenu.entryconfigure.assert_called_with(
            7, label='Drop Animation Speed: 100 ms (Very Slow)...', state='normal')
        for index in (2, 3):
            c.displayIndex = index
            c.updateTextAnimationSpeedMenu()
            c.textAnimationSpeedMenu.entryconfigure.assert_called_with(
                7, label='Drop Animation Speed...', state='disabled')
