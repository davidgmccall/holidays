import tkinter as tk
import unittest
from PIL import Image, ImageTk
from controller_fixtures import Display


class CanvasPhotoReuseTests(unittest.TestCase):
    def test_reuse_pixels_resize_and_clear_overlays(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        try:
            root.withdraw()
            d = Display.__new__(Display)
            d.canvas = tk.Canvas(root)
            d.image = Image.new('RGB', (20, 30), 'red')
            d._paintCanvasImage()
            first = d.photoImage
            d.canvas.create_rectangle(0, 0, 10, 10)
            d.image = Image.new('RGB', (20, 30), 'blue')
            d._paintCanvasImage()
            self.assertIs(d.photoImage, first)
            self.assertEqual(ImageTk.getimage(first).getpixel((0, 0)), (0, 0, 255, 255))
            self.assertEqual(len(d.canvas.find_all()), 1)
            d.image = Image.new('RGB', (30, 20), 'green')
            d._paintCanvasImage()
            self.assertIsNot(d.photoImage, first)
            self.assertEqual((d.photoImage.width(), d.photoImage.height()), (30, 20))
            previous = d.photoImage
            d.image = Image.new('RGBA', (30, 20), (255, 0, 0, 0))
            d._paintCanvasImage()
            self.assertIsNot(d.photoImage, previous)
            self.assertEqual(ImageTk.getimage(d.photoImage).getpixel((0, 0))[3], 0)
        finally:
            root.destroy()
