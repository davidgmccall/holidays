import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from element import TestDisplayElement
from load_hol_json.load_hol_json import load_hol_json
def video_entry():
    return {"type": "VideoDisplayElement", "video": "YmFk", "duration": 1,
            "sampling": 1, "videoStart": -1, "videoStop": -2,
            "topColor": "#000000", "bottomColor": "#ffffff", "source": "broken.mp4"}


class MalformedVideoEntries(unittest.TestCase):
    def load(self, entry):
        output = io.StringIO()
        with redirect_stdout(output):
            result = load_hol_json(io.StringIO(json.dumps([
                entry, {"type": "TestDisplayElement", "duration": 1}
            ])))
        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], TestDisplayElement)
        self.assertIn("video element 1", output.getvalue())
        return output.getvalue()

    def test_missing_video_field(self):
        entry = video_entry()
        del entry["video"]
        self.assertIn("'video'", self.load(entry))

    def test_missing_required_video_setting(self):
        entry = video_entry()
        del entry["sampling"]
        self.assertIn("'sampling'", self.load(entry))

    def test_invalid_base64(self):
        entry = video_entry()
        entry["video"] = "%%%not base64%%%"
        self.assertIn("broken.mp4", self.load(entry))

    def test_non_string_base64(self):
        entry = video_entry()
        entry["video"] = None
        self.assertIn("Base64 string", self.load(entry))

    def test_empty_video_data(self):
        entry = video_entry()
        entry["video"] = ""
        self.assertIn("video data is empty", self.load(entry))

    def test_valid_base64_reaches_constructor(self):
        entry = video_entry()
        marker = object()
        with patch("load_hol_json.load_hol_json.VideoDisplayElement", return_value=marker) as ctor:
            result = load_hol_json(io.StringIO(json.dumps([entry])))
        self.assertEqual(result, [marker])
        self.assertEqual(ctor.call_args.kwargs["data"], b"bad")
