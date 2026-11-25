"""Headless tests for media import and playlist insertion paths."""
import os
import sys
import types
import tempfile
import unittest
from unittest.mock import Mock, patch
from PIL import Image

if 'pushover' not in sys.modules:
    try:
        import pushover
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')
from display import Display


from controller_fixtures import media_controller


class ControllerMediaImportTests(unittest.TestCase):
    def controller(self):
        return media_controller()

    def test_query_image_centered_small_image(self):
        c = self.controller()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'small.png')
            Image.new('RGB', (4, 2), 'red').save(path)
            added, image, name = c.queryImage(imageFileName=path)
            self.assertTrue(added)
            self.assertEqual(name, path)
            self.assertEqual(image.getpixel((6, 4)), (255, 0, 0))
            self.assertEqual(image.getpixel((0, 0)), (0, 0, 0))
            self.assertEqual(c.lastImageFileName, path)

    def test_query_image_resizes_wide_and_tall_images(self):
        for size in ((24, 6), (6, 24), (40, 40)):
            with self.subTest(size=size), tempfile.TemporaryDirectory() as d:
                c = self.controller()
                path = os.path.join(d, 'large.png')
                Image.new('RGB', size, 'green').save(path)
                added, image, _ = c.queryImage(imageFileName=path)
                self.assertTrue(added)
                self.assertEqual(image.size, (12, 8))
                self.assertIn((0, 128, 0), image.get_flattened_data())

    def test_query_image_cancel_and_bad_file(self):
        c = self.controller()
        with patch('display.askopenfilename', return_value=''):
            added, _, _ = c.queryImage()
        self.assertFalse(added)
        with patch('display.messagebox.showerror') as error, patch('display.print_exception'):
            added, _, _ = c.queryImage(imageFileName='/does/not/exist.png')
        self.assertFalse(added)
        error.assert_called_once()

    def test_query_image_dialog_uses_previous_directory(self):
        c = self.controller()
        c.lastImageFileName = '/tmp/old.png'
        with patch('display.askopenfilename', return_value='') as dialog:
            c.queryImage()
        self.assertEqual(dialog.call_args.kwargs['initialfile'], 'old.png')
        self.assertEqual(dialog.call_args.kwargs['initialdir'], '/tmp')

    def test_query_video_reads_bytes(self):
        c = self.controller()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'clip.mp4')
            with open(path, 'wb') as f:
                f.write(b'video-content')
            data, name = c.queryVideo(path)
            self.assertEqual((data, name), (b'video-content', path))
            self.assertEqual(c.lastVideoFileName, path)

    def test_query_video_cancel_and_missing_file(self):
        c = self.controller()
        with patch('display.askopenfilename', return_value=''):
            self.assertEqual(c.queryVideo(), (None, ''))
        with patch('display.messagebox.showerror') as error, patch('display.print_exception'):
            data, _ = c.queryVideo('/missing/video.mp4')
        self.assertIsNone(data)
        error.assert_called_once()

    def test_query_video_dialog_remembers_filename(self):
        c = self.controller()
        c.lastVideoFileName = '/tmp/previous.mov'
        with patch('display.askopenfilename', return_value='') as dialog:
            c.queryVideo()
        self.assertEqual(dialog.call_args.kwargs['initialfile'], 'previous.mov')
        self.assertEqual(dialog.call_args.kwargs['initialdir'], '/tmp')

    def test_add_video_success_and_cancel(self):
        c = self.controller()
        with patch('display.VideoDisplayElement', return_value=Mock()) as video:
            c.queryVideo = Mock(return_value=(b'bytes', '/tmp/test.mp4'))
            c.addVideo(videoFileName='/tmp/test.mp4')
        self.assertEqual(len(c.displayElements), 1)
        self.assertEqual(video.call_args.kwargs['source'], 'test.mp4')
        c.removeTest.assert_called_once()
        c.setDisplayElement.assert_called_once_with(0)
        c.queryVideo.return_value = (None, '')
        c.cancelUndo = False
        c.addVideo()
        self.assertTrue(c.cancelUndo)
        self.assertEqual(len(c.displayElements), 1)

    def test_add_image_from_current_canvas(self):
        c = self.controller()
        with patch('display.ImageDisplayElement', return_value=Mock()) as constructor:
            c.addImage()
        self.assertEqual(len(c.displayElements), 1)
        self.assertEqual(constructor.call_args.kwargs['duration'], 5)
        c.setDisplayElement.assert_called_once_with(0)

    def test_add_image_from_file_and_cancel(self):
        c = self.controller()
        c.queryImage = Mock(return_value=(True, c.image, '/tmp/added.png'))
        with patch('display.ImageDisplayElement', return_value=Mock()) as constructor:
            c.addImage(query=True)
        self.assertEqual(constructor.call_args.kwargs['source'], 'added.png')
        c.queryImage.return_value = (False, c.image, '')
        c.cancelUndo = False
        c.addImage(query=True)
        self.assertTrue(c.cancelUndo)
        self.assertEqual(len(c.displayElements), 1)


if __name__ == '__main__':
    unittest.main()
