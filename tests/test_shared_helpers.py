"""Regression contracts for shared serialization and scaling menus."""
import io
import unittest
from unittest.mock import Mock, patch

from display import Display
from element.display import DisplayElement
from PIL import Image


class SharedHelpersTests(unittest.TestCase):
    def test_scaling_callbacks_keep_order_and_distinct_modes(self):
        for kind, method in (("Image", "addImage"), ("Video", "addVideo")):
            with self.subTest(kind=kind), patch("display.Menu") as factory:
                controller = Display.__new__(Display)
                setattr(controller, "new" + kind + "ParentMenu", None)
                callback = Mock()
                setattr(controller, method, callback)
                getattr(controller, "addNew" + kind + "Menu")(Mock())
                commands = factory.return_value.add_command.call_args_list
                self.assertEqual([c.kwargs['label'] for c in commands],
                                 ["Lanczos Scaling", "Bicubic Scaling", "Bilinear Scaling", "Nearest Scaling"])
                for command, mode in zip(commands, (Image.LANCZOS, Image.BICUBIC, Image.BILINEAR, Image.NEAREST)):
                    command.kwargs['command']()
                    expected = {'sampling': mode}
                    if kind == 'Image':
                        expected['query'] = True
                    callback.assert_called_once_with(**expected)
                    callback.reset_mock()

    def test_transition_json_and_utf8_format(self):
        transition = Mock(name='transition')
        transition.name = 'No In'
        self.assertIsNone(DisplayElement._transitionJson(transition, 'No In'))
        transition.dumpJson.assert_not_called()
        self.assertIsNone(DisplayElement._transitionJson(None, 'No Out'))
        transition.name = 'Fade In'
        transition.dumpJson.return_value = '{"name": "Fade In"}'
        payload = {'text': 'Noël', 'transIn': DisplayElement._transitionJson(transition, 'No In')}
        output = io.BytesIO()
        DisplayElement._writeJson(output, payload)
        self.assertEqual(output.getvalue(), '{\n  "text": "Noël",\n  "transIn": {\n    "name": "Fade In"\n  }\n}'.encode('utf-8'))
