"""Regression tests for reachable animation and controller boundaries."""
import unittest
from datetime import datetime, timedelta, date
from unittest.mock import Mock, patch
from PIL import Image, ImageFont
from element.text_display import TextDisplayElement
from element.until_display import UntilDisplayElement
from global_vars import Vars
from transition.random import Random
from controller_fixtures import scheduling_controller

from controller_fixtures import editing_controller

class AnimationEdges(unittest.TestCase):
    def test_reverse_scroll_wraps_and_moves_back(self):
        e = TextDisplayElement(data='Long text', wordsPerLine=False)
        e.textWidth = 3 * Vars.GRID_X_STEP_WIDTH
        e.transIn.reset(active=False)
        e.transOut.reset(active=False)
        e.offsetX = 0
        e.stepAnimationBackward()
        self.assertEqual(e.offsetX, e.textWidth)
        e.stepAnimationBackward()
        self.assertEqual(e.offsetX, e.textWidth - Vars.GRID_X_STEP_WIDTH)

    def test_tall_scroll_text_uses_outgoing_frame(self):
        e = TextDisplayElement(data='Tall text', wordsPerLine=False)
        e.font = ImageFont.truetype(e.fontPath, 64)
        screen = Mock(width=100, height=12, numPixelsX=1)
        e.transIn.reset(active=False)
        frame = Image.new('RGB', (100, 12), 'blue')
        e.transOut = Mock(active=True)
        e.transOut.display.return_value = frame
        self.assertIs(e.display(screen), frame)
        self.assertGreater(e.textHeight, screen.height)
        e.transOut.display.assert_called_once_with(e.image, 100, 12, screen.getNextImage(), screen.getBackgroundColor())
        e.offsetX = -1
        e.display(screen)

    def test_random_resizes_both_compositing_layers(self):
        with patch.multiple(Vars, EDITMODE=False, DISPLAY_X_WIDTH=24, DISPLAY_Y_HEIGHT=24, GRID_X_STEP_WIDTH=8, GRID_Y_STEP_HEIGHT=8):
            e = Random(steps=4, useOther=True)
            frame = e.display(Image.new('RGB', (12, 12), 'red'), 24, 24, Image.new('RGB', (8, 8), 'blue'))
            self.assertEqual(frame.size, (24, 24))
            self.assertEqual(frame.getpixel((0, 0)), (0, 0, 255, 255))

    def test_poll_refreshes_expired_debug_deadline(self):
        c = scheduling_controller()
        now = datetime.now().astimezone()
        c.debugSunSetRise = now - timedelta(seconds=1)
        with patch('display.local_now', return_value=now):
            c.poll()
        self.assertEqual(c.debugSunSetRise, now + timedelta(hours=6))

    def test_countdown_dialog_prefills_selected_date(self):
        c = editing_controller()
        c.displayElements = [UntilDisplayElement(data=date(2026, 12, 25))]
        with patch('display.TextDialog') as dialog:
            dialog.return_value.text = None
            self.assertFalse(c.queryUntil())
        self.assertEqual(dialog.call_args.kwargs['text'], '12/25')

    def test_controller_undo_redo_restores_snapshots(self):
        c = scheduling_controller()
        c.undos = [(0, Vars.UNDO_CHANGE, 'before'), (0, Vars.UNDO_CHANGE, 'after')]
        c.undosIndex = 1
        c.displayElements[0] = 'after'
        c.undo()
        self.assertEqual((c.undosIndex, c.displayElements[0]), (0, 'before'))
        c.redo()
        self.assertEqual((c.undosIndex, c.displayElements[0]), (1, 'after'))

    def test_sync_waits_before_advancing_playlist(self):
        from display import Display
        c = Display.__new__(Display)
        c.canvas = Mock()
        c.displayIndex = 0
        first, second = Mock(), Mock()
        first.display.return_value = None
        second.display.return_value = Image.new('RGB', (8, 6))
        c.displayElements = [first, second]
        c.editMode = c.autoSunSetRise = False
        c.animate = True
        c.syncer = Mock()
        c.syncer.syncing.return_value = False
        c.syncer.synced.return_value = False
        c.listbox = Mock()
        c._paintCanvasImage = Mock()
        c.duration = 10
        c.paint()
        c.syncer.sync.assert_called_once_with()
        self.assertEqual(c.displayIndex, 0)
        second.display.assert_not_called()
        c.syncer.syncing.return_value = True
        c.syncer.synced.return_value = True
        c.paint()
        self.assertEqual(c.displayIndex, 1)
        second.stepAnimationForward.assert_called_once_with()
        c._paintCanvasImage.assert_called_once_with()
