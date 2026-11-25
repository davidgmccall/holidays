import unittest
from types import SimpleNamespace
from PIL import Image
from element.video_display import VideoDisplayElement
from element.image_display import ImageDisplayElement
from global_vars import Vars
import undo_history as history


class HistoryMemoryTests(unittest.TestCase):
    def test_deleted_video_snapshot_excludes_runtime_cache(self):
        payload = bytes(1024 * 1024)
        video = VideoDisplayElement(data=payload, topColor='#000000', bottomColor='#000000')
        video._VideoDisplayElement__firstFrame = Image.new('RGB', (100, 100))
        video.buttonImage = object()
        c = SimpleNamespace(displayElements=[object()], displayIndex=0, undos=[], undosIndex=-1)
        history.append(c, history.snapshot(c))
        history.append(c, (0, Vars.UNDO_DELETE, video))
        saved = c.undos[1][2]
        self.assertIsNot(saved, video)
        self.assertIs(saved.data, payload)
        self.assertIsNone(saved._VideoDisplayElement__firstFrame)
        self.assertIsNone(saved.buttonImage)
        video.duration += 1
        self.assertNotEqual(saved.duration, video.duration)

    def test_deleted_image_snapshot_is_independent(self):
        image = ImageDisplayElement(data=Image.new('RGB', (Vars.PREFERRED_IMAGE_X_WIDTH, Vars.PREFERRED_IMAGE_Y_HEIGHT)))
        c = SimpleNamespace(displayElements=[object()], displayIndex=0, undos=[], undosIndex=-1)
        history.append(c, history.snapshot(c))
        history.append(c, (0, Vars.UNDO_DELETE, image))
        saved = c.undos[1][2]
        image.data.putpixel((0, 0), (255, 0, 0))
        self.assertEqual(saved.data.getpixel((0, 0)), (0, 0, 0))
