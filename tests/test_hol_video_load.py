import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from load_hol_json.load_hol_json import load_hol_json
from element import TestDisplayElement


def video_entry(source="broken.mp4"):
    return {
        "type": "VideoDisplayElement", "video": "YmFk", "duration": 1,
        "sampling": 1, "videoStart": -1, "videoStop": -2,
        "topColor": "#000000", "bottomColor": "#ffffff", "source": source,
    }


class HolVideoLoadingFailures(unittest.TestCase):
    def test_bad_video_does_not_prevent_later_elements(self):
        items = [video_entry(), {"type": "TestDisplayElement", "duration": 1}]
        output = io.StringIO()
        with patch("load_hol_json.load_hol_json.VideoDisplayElement", side_effect=ValueError("cannot decode")):
            with redirect_stdout(output):
                result = load_hol_json(io.StringIO(json.dumps(items)))
        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], TestDisplayElement)
        self.assertIn("video element 1 (broken.mp4): cannot decode", output.getvalue())

    def test_multiple_invalid_videos_report_individual_positions(self):
        items = [video_entry("first.mp4"), video_entry("second.mp4"), {"type": "TestDisplayElement", "duration": 1}]
        output = io.StringIO()
        with patch("load_hol_json.load_hol_json.VideoDisplayElement", side_effect=OSError("unreadable")):
            with redirect_stdout(output):
                result = load_hol_json(io.StringIO(json.dumps(items)))
        self.assertEqual(len(result), 1)
        self.assertIn("element 1 (first.mp4)", output.getvalue())
        self.assertIn("element 2 (second.mp4)", output.getvalue())

    def test_valid_video_is_retained(self):
        sentinel = object()
        with patch("load_hol_json.load_hol_json.VideoDisplayElement", return_value=sentinel):
            result = load_hol_json(io.StringIO(json.dumps([video_entry()])))
        self.assertEqual(result, [sentinel])

    def test_bad_video_alone_uses_existing_fallback(self):
        with patch("load_hol_json.load_hol_json.VideoDisplayElement", side_effect=ValueError("invalid")):
            with redirect_stdout(io.StringIO()):
                result = load_hol_json(io.StringIO(json.dumps([video_entry(None)])))
        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], TestDisplayElement)
