"""Regression coverage for remaining element and transition boundary paths."""
import contextlib
import io
import unittest
from unittest.mock import Mock, patch
from PIL import Image
from element.display import DisplayElement
from element.image_display import ImageDisplayElement
from element.text_display import TextDisplayElement
from element.video_display import VideoDisplayElement
from global_vars import Vars
from transition import Transition, FadeIn, FadeOut, Spiral, Zoomer
from load_hol_json.load_hol_json import _load_element_transition


class ElementEdges(unittest.TestCase):
    def test_transition_replacement_copies_and_duration_tracks_phase(self):
        e = DisplayElement(duration=77)
        incoming = FadeIn(duration=11, steps=4)
        outgoing = FadeOut(duration=22, steps=4)
        e.setTransIn(incoming)
        e.setTransOut(outgoing)
        self.assertIsNot(e.transIn, incoming)
        self.assertIsNot(e.transOut, outgoing)
        e.transIn.reset()
        self.assertEqual(e.getDuration(), 11)
        e.transIn.reset(active=False)
        e.transOut.reset()
        self.assertEqual(e.getDuration(), 77)
        e.transOut.stepAnimationForward()
        self.assertEqual(e.getDuration(), 22)
        self.assertFalse(outgoing.active)
        e.transOut.reset(active=False)
        e.displayed = True
        e.stepAnimationBackward()
        self.assertFalse(e.displayed)

    def test_preview_width_string_and_minimum(self):
        e = DisplayElement()
        with patch('tkinter.Button') as button:
            self.assertEqual(e._createButton(Mock(), '80', 'label'), 100)
            self.assertIs(e.button, button.return_value)
            self.assertEqual(e._createButton(Mock(), 120, 'label'), 120)

    def test_image_render_resizes_without_mutating_source(self):
        source = Image.new('RGB', (2, 3), 'red')
        e = ImageDisplayElement(data=source)
        e.displayed = False
        with patch.multiple(Vars, DISPLAY_X_WIDTH=8, DISPLAY_Y_HEIGHT=6):
            result = e.display(Mock())
        self.assertEqual(result.size, (8, 6))
        self.assertEqual(result.getpixel((7, 5)), (255, 0, 0))
        self.assertEqual(source.size, (2, 3))

    def test_short_scroll_reverse_toggles_boundary(self):
        e = TextDisplayElement(data='I', wordsPerLine=False)
        e.textWidth = 0
        e.offsetX = 0
        e.stepAnimationBackward()
        self.assertEqual(e.offsetX, -Vars.GRID_X_STEP_WIDTH)
        e.stepAnimationBackward()
        self.assertEqual(e.offsetX, 0)
        e.setTransIn(FadeIn(steps=3))
        e.transIn.reset(active=False)
        e.stepAnimationBackward()
        self.assertEqual(e.offsetX, -Vars.GRID_X_STEP_WIDTH)
        self.assertTrue(e.transIn.active)

    def test_video_reverse_repeat_boundary(self):
        e = VideoDisplayElement.__new__(VideoDisplayElement)
        e._initializeRuntimeState()
        e.startIndex, e.stopIndex, e.repeat = 0, 2, 2
        e.displayed = False
        e.transIn = Mock(active=False)
        e.transOut = Mock(active=False)
        decoder = Mock()
        decoder.get.return_value = 0
        e._VideoDisplayElement__video = decoder
        e._VideoDisplayElement__currentRepeat = 2
        e.stepAnimationBackward()
        self.assertTrue(e.displayed)
        self.assertEqual(e.currentRepeat, 1)
        decoder.set.assert_called_once()


class TransitionLoadEdges(unittest.TestCase):
    def test_generic_transition_types(self):
        for name, cls in [('No Transition', Transition), ('Spiral', Spiral), ('Zoomer', Zoomer)]:
            with self.subTest(name=name):
                payload = dict(name=name, direction='out', duration=17, steps=3,
                               useOther=True, spiralDirection='in')
                result = _load_element_transition({'transOut': payload}, 'transOut', Vars.TRANSITION_OUT, 0)
                self.assertIs(type(result), cls)
                if cls is not Transition:
                    self.assertEqual(result.duration, 17)
                    self.assertEqual(result.direction, Vars.TRANSITION_OUT)
                    self.assertTrue(result.useOther)

    def test_invalid_transition_name_type_is_rejected(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            result = _load_element_transition({'transIn': {'name': 42}}, 'transIn', Vars.TRANSITION_IN, 3)
        self.assertIsNone(result)
        self.assertIn('transition name must be a string', output.getvalue())


class ControllerBoundaryTests(unittest.TestCase):
    def test_seasonal_pause_blanks_screen(self):
        from display import Display
        c = Display.__new__(Display)
        c.canvas = Mock()
        c.displayIndex = 0
        element = Mock()
        element.getDuration.return_value = 10
        c.displayElements = [element]
        c.editMode = c.animate = False
        c.syncer = None
        c.autoSunSetRise = True
        c.seasons = Mock()
        c.width, c.height, c.duration = 8, 6, 10
        c._paintCanvasImage = Mock()
        c.paint()
        self.assertEqual(c.image.tobytes(), Image.new('RGB', (8, 6), 'black').tobytes())
        element.display.assert_not_called()
        c._paintCanvasImage.assert_called_once()

    def test_selection_updates_undo_snapshot(self):
        from display import Display
        c = Display.__new__(Display)
        c.displayElements = ['first', 'second']
        c.undos = [None]
        c.undosIndex = 0
        c.undoParentMenu = None
        c.setDisplayElement = Mock(side_effect=lambda index: setattr(c, 'displayIndex', index))
        c.paint = Mock()
        c.setDisplayElementUpdateUndo(1)
        self.assertEqual(c.undos, [(1, Vars.UNDO_CHANGE, 'second')])
        c.paint.assert_called_once_with(force=True)

    def test_export_uses_uppercase_after_lowercase_collisions(self):
        from display import Display
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        import string
        c = Display.__new__(Display)
        c.animate = False
        c.setAnimation = Mock()
        c.lastExportDirName = None
        c.file = 'holiday.hol'
        c.displayElements = [ImageDisplayElement(data=Image.new('RGB', (2, 2), 'red'))]
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for suffix in ['', *string.ascii_lowercase]:
                (root / f'holiday.1{suffix}.png').write_bytes(b'existing')
            with patch('display.askdirectory', return_value=folder):
                c.exportImages()
            with Image.open(root / 'holiday.1A.png') as exported:
                self.assertEqual(exported.getpixel((0, 0)), (255, 0, 0))
            self.assertEqual((root / 'holiday.1z.png').read_bytes(), b'existing')

    def test_pattern_wraps_second_color_to_next_row(self):
        from element.test_display import TestDisplayElement
        from types import SimpleNamespace
        e = TestDisplayElement()
        e.curX = 0
        frame = e.display(SimpleNamespace(width=16, height=32, numPixelsX=8, numPixelsY=8))
        self.assertEqual(frame.getpixel((2, 10)), (0, 0, 255))

    def test_countdown_repr_includes_date(self):
        from element.until_display import UntilDisplayElement
        from datetime import date
        e = UntilDisplayElement(data=date(2026, 12, 25), duration=123)
        self.assertIn('123 ms', repr(e))
        self.assertIn('12-25', repr(e))
