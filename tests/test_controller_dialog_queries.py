"""Headless checks for controller numeric dialogs and text settings."""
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


class ControllerDialogQueriesMoreTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.root = object()
        c.animate = False
        c.setAnimation = Mock()
        c.paint = Mock()
        c.poll = Mock()
        c.duration = 200
        c.minDuration = 10
        c.transInDuration = 20
        c.transOutDuration = 30
        c.transInSteps = 4
        c.transOutSteps = 5
        c.numPixelsX = 16
        c.numPixelsY = 16
        c.height = 160
        c.adjYText = 1
        c.adjHeightText = 2
        c.adjYTextParentMenu = None
        c.adjHeightTextParentMenu = None
        c.setTextParentMenu = None
        c.fontText = 'old text'
        for field, val in [('repeatCnt', 2), ('startIndex', 1), ('stopIndex', 10),
                           ('maxIndex', 20), ('cropTop', 1), ('cropBottom', 2),
                           ('cropLeft', 3), ('cropRight', 4), ('cropWidth', 64),
                           ('cropHeight', 32)]:
            var = Mock()
            var.get.return_value = val
            setattr(c, field, var)
        return c

    def test_video_numeric_dialog_accepts_value_or_cancellation(self):
        cases = [('RepeatCnt', 2, 1, 10), ('StartIndex', 1, 0, 10),
                 ('StopIndex', 10, 1, 20), ('CropTop', 1, 0, 29),
                 ('CropBottom', 2, 0, 30), ('CropLeft', 3, 0, 59),
                 ('CropRight', 4, 0, 60)]
        for name, initial, lower, upper in cases:
            for answer in (None, 6):
                with self.subTest(name=name, answer=answer):
                    c = self.controller()
                    setter = Mock()
                    setattr(c, 'set' + name, setter)
                    with patch('display.NumberDialog') as dialog:
                        dialog.return_value.value = answer
                        getattr(c, 'query' + name)()
                        self.assertEqual(dialog.call_args.args, (c.root, initial))
                        self.assertEqual(dialog.call_args.kwargs['from_'], lower)
                        self.assertEqual(dialog.call_args.kwargs['to'], upper)
                    if answer is None:
                        setter.assert_not_called()
                    else:
                        setter.assert_called_once_with(answer)

    def test_transition_and_animation_duration_queries(self):
        cases = [('queryDuration', 'setDuration', 200),
                 ('queryTransInDuration', 'setTransInDuration', 20),
                 ('queryTransOutDuration', 'setTransOutDuration', 30),
                 ('queryTransInSteps', 'setTransInSteps', 4),
                 ('queryTransOutSteps', 'setTransOutSteps', 5)]
        for query, setter_name, current in cases:
            for answer in (None, 9):
                with self.subTest(query=query, answer=answer):
                    c = self.controller()
                    setter = Mock()
                    setattr(c, setter_name, setter)
                    with patch('display.NumberDialog') as dialog:
                        dialog.return_value.value = answer
                        getattr(c, query)()
                        self.assertEqual(dialog.call_args.args, (c.root, current))
                    if answer is None:
                        setter.assert_not_called()
                    else:
                        setter.assert_called_once_with(answer)

    def test_text_offset_queries_and_menu_entries(self):
        for query, setter_name, initial in [('queryAdjYText', 'setAdjYText', 1),
                                            ('queryAdjHeightText', 'setAdjHeightText', 2)]:
            for answer in (None, 7):
                with self.subTest(query=query, answer=answer):
                    c = self.controller()
                    setter = Mock()
                    setattr(c, setter_name, setter)
                    with patch('display.NumberDialog') as dialog:
                        dialog.return_value.value = answer
                        getattr(c, query)()
                        self.assertEqual(dialog.call_args.args, (c.root, initial))
                        self.assertEqual(dialog.call_args.kwargs['from_'], -80)
                        self.assertEqual(dialog.call_args.kwargs['to'], 80)
                    if answer is None:
                        setter.assert_not_called()
                    else:
                        setter.assert_called_once_with(answer)

    def test_query_text_returns_false_for_empty_or_cancelled_input(self):
        for value, expected in [(None, False), ('', False), ('updated', True)]:
            with self.subTest(value=value):
                c = self.controller()
                c.setFontText = Mock()
                with patch('display.TextDialog') as dialog:
                    dialog.return_value.text = value
                    self.assertEqual(c.queryText(), expected)
                    self.assertEqual(dialog.call_args.kwargs['text'], 'old text')
                if expected:
                    c.setFontText.assert_called_once_with('updated')
                else:
                    c.setFontText.assert_not_called()

    def test_font_text_and_offset_updates_propagate_and_refresh_menus(self):
        for setter, attribute, method, menu_field, index, value in [
            ('setAdjYText', 'adjYText', 'setAdjYText', 'adjYTextParentMenu', 4, 7),
            ('setAdjHeightText', 'adjHeightText', 'setAdjHeightText', 'adjHeightTextParentMenu', 5, 8),
            ('setFontText', 'fontText', 'setText', 'setTextParentMenu', 1, 'hello')]:
            for propagate in (False, True):
                with self.subTest(setter=setter, propagate=propagate):
                    c = self.controller()
                    c.callDisplayElementFunc = Mock()
                    menu = Mock()
                    setattr(c, menu_field, menu)
                    if attribute in ("adjYText", "adjHeightText"):
                        index = 12
                        setattr(c, attribute + "MenuIndex", index)
                    getattr(c, setter)(value, passToDisplayElement=propagate)
                    self.assertEqual(getattr(c, attribute), value)
                    self.assertEqual(menu.entryconfigure.call_args.args[0], index)
                    if propagate:
                        c.callDisplayElementFunc.assert_called_once_with(method, value)
                    else:
                        c.callDisplayElementFunc.assert_not_called()

    def test_offset_menu_creation_is_idempotent(self):
        for method, field in [('addAdjYTextMenu', 'adjYTextParentMenu'),
                              ('addAdjHeightTextMenu', 'adjHeightTextParentMenu')]:
            with self.subTest(method=method):
                c = self.controller()
                menu = Mock()
                getattr(c, method)(menu)
                getattr(c, method)(menu)
                self.assertIs(getattr(c, field), menu)
                menu.add_command.assert_called_once()
