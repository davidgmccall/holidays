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
    image = Image.new("RGB", (4, 4), "red")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return {"type": "ImageDisplayElement", "img": base64.b64encode(buffer.getvalue()).decode(),
            "duration": 1, "foregroundColor": "#000000", "backgroundColor": "#ffffff", "source": "photo.png"}


class MalformedImageEntries(unittest.TestCase):
    def load_bad(self, entry):
        output = io.StringIO()
        with redirect_stdout(output):
            result = load_hol_json(io.StringIO(json.dumps([
                entry, {"type": "TestDisplayElement", "duration": 1}
            ])))
        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], TestDisplayElement)
        self.assertIn("image element 1", output.getvalue())
        self.assertIn("photo.png", output.getvalue())
        return output.getvalue()

    def test_missing_image(self):
        entry = image_entry(); del entry["img"]
        self.assertIn("'img'", self.load_bad(entry))

    def test_non_string_image(self):
        entry = image_entry(); entry["img"] = None
        self.assertIn("Base64 string", self.load_bad(entry))

    def test_invalid_base64(self):
        entry = image_entry(); entry["img"] = "%%%"
        self.assertIn("image element 1", self.load_bad(entry))

    def test_empty_data(self):
        entry = image_entry(); entry["img"] = ""
        self.assertIn("image data is empty", self.load_bad(entry))

    def test_corrupt_image(self):
        entry = image_entry(); entry["img"] = base64.b64encode(b"not an image").decode()
        self.assertIn("image element 1", self.load_bad(entry))

    def test_missing_required_setting(self):
        entry = image_entry(); del entry["duration"]
        self.assertIn("'duration'", self.load_bad(entry))

    def test_valid_image_reaches_constructor(self):
        entry = image_entry(); marker = object()
        with patch("load_hol_json.load_hol_json.ImageDisplayElement", return_value=marker) as ctor:
            result = load_hol_json(io.StringIO(json.dumps([entry])))
        self.assertEqual(result, [marker])
        self.assertIsInstance(ctor.call_args.kwargs["data"], Image.Image)
