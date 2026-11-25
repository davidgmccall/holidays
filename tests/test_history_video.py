import unittest
from types import SimpleNamespace
from unittest.mock import Mock
import undo_history as history
from global_vars import Vars
from element.video_display import VideoDisplayElement


class HistoryVideoTests(unittest.TestCase):
    def video(self):
        return VideoDisplayElement(data=b'video', topColor='#000000', bottomColor='#000000')

    def attach(self, video):
        decoder = Mock()
        video._VideoDisplayElement__video = decoder
        return decoder

    def controller(self, elements):
        c = SimpleNamespace(displayElements=elements, displayIndex=0, undos=[], undosIndex=-1)
        c.setDisplayElement = lambda index: setattr(c, 'displayIndex', index)
        c.appendUndo = lambda entry: history.append(c, entry)
        history.clear(c)
        return c

    def test_change_releases_both_directions(self):
        video = self.video()
        c = self.controller([video])
        decoder = self.attach(video)
        video.duration += 10
        history.append(c, history.snapshot(c))
        history.undo(c)
        decoder.release.assert_called_once_with()
        restored = c.displayElements[0]
        self.assertIsNone(restored._VideoDisplayElement__video)
        self.assertEqual(restored.data, video.data)
        decoder = self.attach(restored)
        history.redo(c)
        decoder.release.assert_called_once_with()
        self.assertEqual(c.displayElements[0].duration, video.duration)

    def test_structural_removal_releases_decoder(self):
        c = self.controller([object()])
        video = self.video()
        c.displayElements.append(video)
        c.displayIndex = 1
        history.append(c, (1, Vars.UNDO_INSERT, video))
        decoder = self.attach(video)
        history.undo(c)
        decoder.release.assert_called_once_with()
        history.redo(c)
        restored = c.displayElements.pop(1)
        c.displayIndex = 0
        history.append(c, (1, Vars.UNDO_DELETE, restored))
        history.undo(c)
        decoder = self.attach(c.displayElements[1])
        history.redo(c)
        decoder.release.assert_called_once_with()
        self.assertEqual(len(c.displayElements), 1)

    def test_move_preserves_decoder(self):
        video = self.video()
        c = self.controller([video, object()])
        decoder = self.attach(video)
        c.displayElements.append(c.displayElements.pop(0))
        c.displayIndex = 1
        history.append(c, (0, Vars.UNDO_MOVE, 1))
        history.undo(c)
        history.redo(c)
        decoder.release.assert_not_called()
        self.assertIs(c.displayElements[1], video)
