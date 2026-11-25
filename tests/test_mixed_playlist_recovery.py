"""Integration regression tests for recovering valid entries from mixed .hol playlists."""
import base64
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from PIL import Image
from element import TestDisplayElement
from load_hol_json.load_hol_json import load_hol_json


def image_entry():
    image = Image.new("RGB", (2, 2), "red")
    data = io.BytesIO()
    image.save(data, format="PNG")
    return {"type": "ImageDisplayElement", "img": base64.b64encode(data.getvalue()).decode(),
            "duration": 1, "foregroundColor": "black", "backgroundColor": "white",
            "source": "valid.png"}


def test_entry(duration=1, **kwargs):
    return {"type": "TestDisplayElement", "duration": duration, **kwargs}


class MixedPlaylistRecoveryTests(unittest.TestCase):
    def load(self, entries):
        output = io.StringIO()
        with redirect_stdout(output):
            elements = load_hol_json(io.StringIO(json.dumps(entries)))
        return elements, output.getvalue()

    def test_corrupt_media_and_unsupported_types_preserve_valid_test_elements(self):
        entries = [test_entry(1),
                   {"type": "ImageDisplayElement", "img": "%%%", "source": "bad.png"},
                   {"type": "VideoDisplayElement", "video": "%%%", "source": "bad.mp4"},
                   {"type": "UnknownFutureElement"}, test_entry(5)]
        elements, log = self.load(entries)
        self.assertEqual([element.duration for element in elements], [1, 5])
        self.assertIn("image element 2 (bad.png)", log)
        self.assertIn("video element 3 (bad.mp4)", log)
        self.assertIn("element 4: unsupported element type", log)

    def test_invalid_transition_does_not_remove_valid_image_or_following_element(self):
        entries = [image_entry(), test_entry(4)]
        entries[0]["transIn"] = {"name": "Unknown transition"}
        marker = object()
        with patch("load_hol_json.load_hol_json.ImageDisplayElement", return_value=marker) as ctor:
            elements, log = self.load(entries)
        self.assertIs(elements[0], marker)
        self.assertIsInstance(elements[1], TestDisplayElement)
        self.assertIn("transIn for element 1", log)
        self.assertIsNone(ctor.call_args.kwargs["transIn"])

    def test_invalid_outgoing_transition_only_replaces_outgoing_transition(self):
        entries = [test_entry(2, transIn=None, transOut={"name": "Bogus"}), test_entry(3)]
        elements, log = self.load(entries)
        self.assertEqual(len(elements), 2)
        self.assertEqual(elements[0].transOut.name, "No Out")
        self.assertEqual(elements[0].transIn.name, "No In")
        self.assertIn("transOut for element 1", log)

    def test_non_object_entries_and_bad_test_entries_do_not_disrupt_order(self):
        elements, log = self.load([None, test_entry(1), [], {"type": "TestDisplayElement"}, test_entry(7)])
        self.assertEqual([element.duration for element in elements], [1, 7])
        self.assertIn("element 1: expected an object", log)
        self.assertIn("element 3: expected an object", log)
        self.assertIn("test element 4", log)

    def test_all_invalid_entries_use_fallback(self):
        elements, log = self.load([None, {"type": "FutureElement"},
                                   {"type": "ImageDisplayElement", "img": "!"}])
        self.assertEqual(len(elements), 1)
        self.assertIsInstance(elements[0], TestDisplayElement)
        self.assertIn("element 2: unsupported element type", log)

    def test_valid_image_after_corrupt_video_is_loaded(self):
        marker = object()
        entries = [{"type": "VideoDisplayElement", "video": "!", "source": "broken.mp4"}, image_entry()]
        with patch("load_hol_json.load_hol_json.ImageDisplayElement", return_value=marker):
            elements, log = self.load(entries)
        self.assertEqual(elements, [marker])
        self.assertIn("video element 1 (broken.mp4)", log)

    def test_malformed_transition_on_bad_entry_does_not_affect_later_entry(self):
        entries = [{"type": "ImageDisplayElement", "img": "!", "transIn": "bad"}, test_entry(9)]
        elements, log = self.load(entries)
        self.assertEqual([element.duration for element in elements], [9])
        self.assertIn("transIn for element 1", log)
        self.assertIn("image element 1", log)
