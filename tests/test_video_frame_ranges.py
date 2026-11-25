import unittest
from element.video_display import VideoDisplayElement
from video_fixtures import runtime_video


class VideoFrameRangeTests(unittest.TestCase):
    def setUp(self):
        self.element = runtime_video()
        self.element.startIndex = -1
        self.element.stopIndex = -2

    def test_legacy_sentinels_are_accepted(self):
        self.element.setStartIndex(-1)
        self.element.setStopIndex(-2)
        self.assertEqual((self.element.startIndex, self.element.stopIndex), (-1, -2))

    def test_reversed_explicit_range_is_rejected_without_mutation(self):
        self.element.setStartIndex(3)
        self.element.setStopIndex(7)
        with self.assertRaises(ValueError):
            self.element.setStartIndex(8)
        with self.assertRaises(ValueError):
            self.element.setStopIndex(2)
        self.assertEqual((self.element.startIndex, self.element.stopIndex), (3, 7))

    def test_invalid_negative_indices_are_rejected(self):
        with self.assertRaises(ValueError):
            self.element.setStartIndex(-3)
        with self.assertRaises(ValueError):
            self.element.setStopIndex(-3)

    def test_valid_explicit_range_and_equal_bounds(self):
        self.element.setStopIndex(5)
        self.element.setStartIndex(5)
        self.assertEqual((self.element.startIndex, self.element.stopIndex), (5, 5))
