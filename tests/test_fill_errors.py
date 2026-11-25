"""The fill tool ignores only expected pixel-boundary failures."""
from drawing_tools import fill
import unittest
from PIL import Image


class FillExceptionTests(unittest.TestCase):
    def run_fill(self, image, x=0, y=0):
        fill(image, x, y, (255, 0, 0))

    def test_boundary_neighbors_do_not_fail(self):
        image = Image.new("RGB", (2, 2), (0, 0, 0))
        self.run_fill(image)
        self.assertEqual(image.getpixel((1, 1)), (255, 0, 0))

    def test_unexpected_neighbor_read_error_propagates(self):
        class Pixels:
            def __getitem__(self, xy):
                if xy == (0, 0):
                    return (0, 0, 0)
                raise RuntimeError("corrupt pixel access")
            def __setitem__(self, xy, value):
                pass
        class FakeImage:
            def load(self):
                return Pixels()
        with self.assertRaisesRegex(RuntimeError, "corrupt pixel access"):
            self.run_fill(FakeImage())

    def test_unexpected_pixel_write_error_propagates(self):
        class Pixels:
            def __getitem__(self, xy):
                return (0, 0, 0)
            def __setitem__(self, xy, value):
                raise RuntimeError("write failure")
        class FakeImage:
            def load(self):
                return Pixels()
        with self.assertRaisesRegex(RuntimeError, "write failure"):
            self.run_fill(FakeImage())
