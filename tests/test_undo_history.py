"""History navigation without a Tk window."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import undo_history as history
from global_vars import Vars


class UndoHistoryTests(unittest.TestCase):
    def controller(self):
        c = SimpleNamespace(displayElements=[['a'], ['b']], displayIndex=0,
                            undos=[], undosIndex=-1)
        c.setDisplayElement = lambda index: setattr(c, 'displayIndex', index)
        c.appendUndo = lambda entry: history.append(c, entry)
        history.clear(c)
        return c

    def test_snapshot_isolation_and_boundary_navigation(self):
        c = self.controller()
        history.undo(c)
        self.assertEqual(c.undosIndex, 0)
        c.displayElements[0].append('edited')
        history.append(c, history.snapshot(c))
        history.undo(c)
        self.assertEqual(c.displayElements[0], ['a'])
        history.redo(c)
        history.redo(c)
        self.assertEqual(c.undosIndex, 1)
        self.assertEqual(c.displayElements[0], ['a', 'edited'])
        c.displayElements[0].append('later')
        self.assertEqual(c.undos[1][2], ['a', 'edited'])

    def test_structural_history_limit_keeps_complete_pairs(self):
        c = self.controller()
        with patch.object(Vars, 'UNDO_MAX_NUM', 4):
            for _ in range(5):
                source = c.displayIndex
                target = 1 - source
                c.displayElements.insert(target, c.displayElements.pop(source))
                c.displayIndex = target
                history.append(c, (source, Vars.UNDO_MOVE, target))
                self.assertLessEqual(len(c.undos), 4)
                self.assertEqual(c.undos[0][1], Vars.UNDO_CHANGE)
                self.assertEqual(c.undosIndex, len(c.undos) - 1)
        expected = list(c.displayElements)
        history.undo(c)
        self.assertEqual(c.displayElements, expected[::-1])
        history.undo(c)
        history.redo(c)
        self.assertEqual(c.displayElements, expected)

    def test_insert_delete_roundtrip(self):
        c = self.controller()
        c.displayElements.insert(1, ['new'])
        c.displayIndex = 1
        history.append(c, (1, Vars.UNDO_INSERT, ['new']))
        history.undo(c)
        self.assertEqual(c.displayElements, [['a'], ['b']])
        history.redo(c)
        self.assertEqual(c.displayElements, [['a'], ['new'], ['b']])
        removed = c.displayElements.pop(1)
        history.append(c, (1, Vars.UNDO_DELETE, removed))
        history.undo(c)
        self.assertEqual(c.displayElements, [['a'], ['new'], ['b']])
        history.redo(c)
        self.assertEqual(c.displayElements, [['a'], ['b']])

    def test_unknown_history_operation_is_ignored(self):
        c = self.controller()
        c.undos.append((0, 'unknown', None))
        c.undosIndex = 1
        history.apply(c)
        self.assertEqual(c.displayElements, [['a'], ['b']])
        self.assertEqual(c.undosIndex, 1)
        self.assertEqual(c.displayIndex, 0)

    def test_replace_current_snapshot(self):
        c = self.controller()
        c.displayIndex = 1
        history.replace_current(c)
        self.assertEqual(c.undos, [(1, Vars.UNDO_CHANGE, ['b'])])

    def test_media_source_survives_history_and_legacy_restore(self):
        import io
        import json
        from PIL import Image
        from element.image_display import ImageDisplayElement
        from element.video_display import VideoDisplayElement
        for element in (
            ImageDisplayElement(data=Image.new('RGB', (Vars.PREFERRED_IMAGE_X_WIDTH, Vars.PREFERRED_IMAGE_Y_HEIGHT)), source='photo.png'),
            VideoDisplayElement(data=b'video', topColor='#000000', bottomColor='#000000', source='clip.mp4'),
        ):
            with self.subTest(element=type(element).__name__):
                c = self.controller()
                c.displayElements[0] = element
                history.clear(c)
                element.duration += 10
                history.append(c, history.snapshot(c))
                for navigate in (history.undo, history.redo):
                    navigate(c)
                    restored = c.displayElements[0]
                    self.assertEqual(restored.source, element.source)
                    output = io.BytesIO()
                    if isinstance(restored, VideoDisplayElement):
                        from unittest.mock import Mock, PropertyMock
                        with patch.object(VideoDisplayElement, "video", new_callable=PropertyMock, return_value=Mock(get=Mock(return_value=1))):
                            restored.dumpJson(output)
                    else:
                        restored.dumpJson(output)
                    self.assertEqual(json.loads(output.getvalue())['source'], element.source)
                legacy = type(element).__new__(type(element))
                legacy.__setstate__(element.__getstate__()[:-1])
                self.assertIsNone(legacy.source)
