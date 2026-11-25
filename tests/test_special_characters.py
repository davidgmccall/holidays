"""Ensure special characters survive .hol serialization and loading."""
import io
import json
import unittest
from unittest.mock import patch, PropertyMock
from PIL import Image
from element import TextDisplayElement, ImageDisplayElement, VideoDisplayElement
from load_hol_json.load_hol_json import load_hol_json


def encoded(element):
    stream = io.BytesIO()
    element.dumpJson(stream)
    return stream.getvalue()


class Decoder:
    def get(self, prop):
        return 3


class SpecialCharacterTests(unittest.TestCase):
    def test_text_roundtrip_quotes_slashes_unicode_and_newlines(self):
        value = 'He said "hi"\\ snowman ☃\nline two'
        raw = encoded(TextDisplayElement(data=value))
        self.assertEqual(json.loads(raw)['text'], value)
        self.assertEqual(load_hol_json(io.BytesIO(b'[' + raw + b']'))[0].data, value)

    def test_image_source_escapes_special_characters(self):
        source = 'C:\\photos\\"winter"\\雪.png'
        obj = ImageDisplayElement(data=Image.new('RGB', (3, 2)), source=source)
        raw = encoded(obj)
        self.assertEqual(json.loads(raw)['source'], source)
        self.assertEqual(load_hol_json(io.BytesIO(b'[' + raw + b']'))[0].source, source)

    def test_video_source_escapes_special_characters(self):
        source = 'C:\\clips\\"fête"\\🎄.mp4'
        obj = VideoDisplayElement(data=b'video', source=source, topColor='#000000', bottomColor='#000000')
        with patch.object(VideoDisplayElement, 'video', new_callable=PropertyMock, return_value=Decoder()):
            raw = encoded(obj)
        self.assertEqual(json.loads(raw)['source'], source)
        with patch('load_hol_json.load_hol_json.VideoDisplayElement') as constructor:
            load_hol_json(io.BytesIO(b'[' + raw + b']'))
        self.assertEqual(constructor.call_args.kwargs['source'], source)

    def test_none_sources_remain_json_null(self):
        obj = ImageDisplayElement(data=Image.new('RGB', (2, 2)))
        self.assertIsNone(json.loads(encoded(obj))['source'])

    def test_existing_boolean_and_video_frame_count_types_remain(self):
        self.assertIsInstance(json.loads(encoded(TextDisplayElement(data='x')))['antiAliasing'], str)
        obj = VideoDisplayElement(data=b'video', topColor='#000000', bottomColor='#000000')
        with patch.object(VideoDisplayElement, 'video', new_callable=PropertyMock, return_value=Decoder()):
            payload = json.loads(encoded(obj))
        self.assertEqual(payload['videoNumFrames'], '3')
