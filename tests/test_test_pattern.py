"""Headless regression tests for the diagnostic test-pattern element."""
import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from element.test_display import TestDisplayElement as Pattern
from global_vars import Vars


class TestPatternCoverageTests(unittest.TestCase):
    def test_json_and_state_roundtrip(self):
        e = Pattern(duration=123)
        output = io.BytesIO()
        e.dumpJson(output)
        data = json.loads(output.getvalue())
        self.assertEqual(data['type'], 'TestDisplayElement')
        self.assertEqual(data['duration'], 123)
        self.assertEqual(e.__getstate__(), 123)
        e.__setstate__(45)
        self.assertEqual(e.duration, 45)
        self.assertIsNone(e.image)
        self.assertIn('45 ms', repr(e))

    def test_render_and_end_of_pattern(self):
        e = Pattern()
        screen = SimpleNamespace(width=32, height=32, numPixelsX=8, numPixelsY=8)
        frame = e.display(screen)
        self.assertEqual(frame.size, (32, 32))
        self.assertIs(e.getImage(), frame)
        self.assertIs(e.display(screen), frame)
        e.curY = 32
        self.assertIsNone(e.display(screen))

    def test_render_wraps_preview_positions(self):
        e = Pattern()
        screen = SimpleNamespace(width=16, height=24, numPixelsX=8, numPixelsY=8)
        e.curX = 12
        self.assertEqual(e.display(screen).size, (16, 24))

    def test_button_preview_and_creation_without_tk(self):
        e = Pattern()
        e._setButtonPreview = Mock()
        e.setButtonImage(80, 20)
        self.assertEqual(e._setButtonPreview.call_args.args[0].size, (40, 20))
        e._createButton = Mock(return_value=80)
        e.button = object()
        self.assertIs(e.getButton(None, 80, 20), e.button)
        e._createButton.assert_called_once()
        self.assertEqual(e._setButtonPreview.call_count, 2)

    def test_background_color(self):
        e = Pattern()
        e.setBackgroundColor('#112233')
        self.assertEqual(e.backgroundColor, (17, 34, 51))

    def test_forward_advances_wraps_and_resets(self):
        e = Pattern()
        e.maxX = Vars.GRID_X_STEP_WIDTH * 3
        e.maxY = Vars.GRID_Y_STEP_HEIGHT * 3
        e.stepAnimationForward()
        self.assertEqual(e.curX, Vars.GRID_X_STEP_WIDTH)
        e.curX = e.maxX - Vars.GRID_X_STEP_WIDTH
        e.stepAnimationForward()
        self.assertEqual((e.curX, e.curY), (0, Vars.GRID_Y_STEP_HEIGHT))
        e.curY = e.maxY
        e.stepAnimationForward()
        self.assertEqual((e.curX, e.curY), (0, 0))

    def test_backward_handles_all_boundaries(self):
        e = Pattern()
        e.maxX = Vars.GRID_X_STEP_WIDTH * 3
        e.maxY = Vars.GRID_Y_STEP_HEIGHT * 3
        e.stepAnimationBackward()
        self.assertEqual((e.curX, e.curY), (e.maxX, e.maxY))
        e.stepAnimationBackward()
        self.assertEqual((e.curX, e.curY), (e.maxX - Vars.GRID_X_STEP_WIDTH, e.maxY - Vars.GRID_Y_STEP_HEIGHT))
        e.curX = 0
        e.stepAnimationBackward()
        self.assertEqual((e.curX, e.curY), (e.maxX - Vars.GRID_X_STEP_WIDTH, e.maxY - 2 * Vars.GRID_Y_STEP_HEIGHT))
        e.stepAnimationBackward()
        self.assertEqual(e.curX, e.maxX - 2 * Vars.GRID_X_STEP_WIDTH)
