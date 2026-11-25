import io
import json
import unittest
from unittest.mock import Mock
from PIL import Image
from element import ImageDisplayElement, TextDisplayElement
from global_vars import Vars
from load_hol_json.load_hol_json import loadTransJson, load_hol_json
from transition import transIns, transOuts, Transition
from playlist_fixtures import serialize


class AdditionalSerializationTests(unittest.TestCase):
    def test_all_registered_transitions_roundtrip(self):
        for template in (*transIns, *transOuts):
            if template.isNone:
                continue
            with self.subTest(name=template.name):
                payload = json.loads(template.dumpJson())
                restored = loadTransJson(payload, template.direction)
                self.assertIs(type(restored), type(template))
                self.assertEqual(json.loads(restored.dumpJson()), payload)

    def test_generic_and_unknown_transition(self):
        self.assertTrue(loadTransJson(None, Vars.TRANSITION_IN).isNone)
        self.assertTrue(loadTransJson(None, Vars.TRANSITION_OUT).isNone)
        self.assertTrue(loadTransJson(None, None).isNone)
        self.assertTrue(loadTransJson({'name':'unknown','direction':'in'}, Vars.TRANSITION_IN).isNone)

    def test_legacy_image_state_resizes_and_clears_preview(self):
        original = ImageDisplayElement(data=Image.new('RGB', (2, 3), 'red'), duration=37)
        state = list(original.__getstate__())
        state[3] = b'RGB'
        restored = ImageDisplayElement.__new__(ImageDisplayElement)
        restored.__setstate__(state)
        self.assertEqual(restored.data.size, (Vars.PREFERRED_IMAGE_X_WIDTH, Vars.PREFERRED_IMAGE_Y_HEIGHT))
        self.assertEqual(restored.data.getpixel((0, 0)), (255, 0, 0))
        self.assertEqual(restored.duration, 37)
        self.assertIsNone(restored.buttonImage)
        self.assertFalse(restored.displayed)

    def test_image_edit_and_render_resize(self):
        element = ImageDisplayElement(data=Image.new('RGB', (2, 3), 'red'))
        element.setImage(Image.new('RGB', (3, 2), 'blue'))
        element.setForegroundColor('#123456')
        element.setBackgroundColor('#654321')
        self.assertEqual(element.foregroundColor[:3], (18, 52, 86))
        self.assertEqual(element.backgroundColor[:3], (101, 67, 33))
        element.displayTransitionFrame = Mock(side_effect=lambda display, image: image)
        result = element.display(Mock())
        self.assertEqual(result.size, (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT))
        self.assertEqual(result.getpixel((0, 0)), (0, 0, 255))
        self.assertIn('ImageDisplayElement', repr(element))

    def test_legacy_transition_state(self):
        for state in [(23, 4, b'Legacy', False, 2, True), (23, 4, 'Legacy', False, 2, True, Vars.TRANSITION_OUT)]:
            restored = Transition.__new__(Transition)
            restored.__setstate__(state)
            self.assertEqual(restored.name, 'Legacy')
            self.assertEqual(restored.duration, 23)
            self.assertEqual(restored.step, 0)
            self.assertFalse(restored.useOther)
            self.assertEqual(restored.direction, state[6] if len(state)==7 else Vars.TRANSITION_IN)

    def test_drop_text_settings_roundtrip(self):
        original = TextDisplayElement(data='Happy Holidays', wordsPerLine=True, animationSpeed=42)
        restored = load_hol_json(io.BytesIO(serialize(original)))[0]
        self.assertEqual(restored.data, original.data)
        self.assertTrue(restored.wordsPerLine)
        self.assertEqual(restored.animationSpeed, 42)
