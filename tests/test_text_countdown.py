"""Regression coverage for text transitions and legacy countdown previews."""
import unittest
import tkinter as tk
from datetime import date, datetime
from unittest.mock import Mock
from element.text_display import TextDisplayElement
from element.until_display import UntilDisplayElement
from global_vars import Vars


class TextCountdownTests(unittest.TestCase):
    def test_legacy_states(self):
        text = TextDisplayElement(data='Café')
        state = list(text.__getstate__()[:10])
        state[0] = 'Café'.encode()
        restored = TextDisplayElement.__new__(TextDisplayElement)
        restored.__setstate__(state)
        self.assertEqual(restored.data, 'Café')
        self.assertFalse(restored.wordsPerLine)
        self.assertEqual(restored.getDuration(), text.getDuration())
        self.assertIn('Café', repr(restored))
        self.assertIsNone(restored.getImage())
        countdown = UntilDisplayElement(data='02/29')
        restored = UntilDisplayElement.__new__(UntilDisplayElement)
        restored.__setstate__(countdown.__getstate__()[:10])
        self.assertEqual(restored.holidayName, 'holiday')
        self.assertEqual(restored.getDaysUntil(datetime(2025, 3, 1)), (date(2028, 2, 29)-date(2025, 3, 1)).days)
        self.assertIsNone(restored.getImage())

    def test_real_previews(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        for element in (TextDisplayElement(data='Scroll', antiAliasing=True), TextDisplayElement(data='Drop text', wordsPerLine=True), UntilDisplayElement(data='12/25')):
            button = element.getButton(root, 200, 40)
            self.assertIs(button, element.button)
            self.assertIsNotNone(element.buttonImage)
            element.setButtonImage('80', 40)
            self.assertEqual(element.buttonImage.width(), 50)

    def test_reverse_scroll_boundaries(self):
        for width in (0, 100):
            e = TextDisplayElement()
            e.textWidth = width
            e.transIn = Mock(active=True, atBegin=True)
            e.transOut = Mock(active=False)
            e.stepAnimationBackward()
            self.assertEqual(e.offsetX, width or -Vars.GRID_X_STEP_WIDTH)
            if width:
                e.transIn.reset.assert_called_once_with(Vars.BACKWARDS, active=False)
                e.transOut.reset.assert_called_once_with(Vars.BACKWARDS)
            e.transIn.atBegin = False
            e.stepAnimationBackward()
            self.assertEqual(e.offsetX, 0)
            e.transIn.stepAnimationBackward.assert_called_once()
            e.transIn.active = False
            e.transOut.active = True
            e.transOut.atBegin = True
            e.stepAnimationBackward()
            self.assertEqual(e.offsetX, width - Vars.GRID_X_STEP_WIDTH)
            e.transOut.atBegin = False
            e.stepAnimationBackward()
            e.transOut.stepAnimationBackward.assert_called_once()
            e.transOut.active = False
            e.transIn.isNone = False
            e.offsetX = 0
            e.stepAnimationBackward()
            self.assertEqual(e.offsetX, -Vars.GRID_X_STEP_WIDTH)
            if not width:
                e.stepAnimationBackward()
                self.assertEqual(e.offsetX, 0)

    def test_forward_transition_completion(self):
        for drop in (False, True):
            e = TextDisplayElement(data='A', wordsPerLine=drop)
            e.transIn = Mock(active=True, atEnd=True)
            e.transOut = Mock(active=False)
            e._dropStarted = True
            e.stepAnimationForward()
            e.transIn.reset.assert_called_once_with(active=False)
            if not drop:
                e.transOut.reset.assert_called_once_with(active=False)
            else:
                e.transIn.active = False
                e.dropFrame = e._dropEndFrame(80, 40)
                e.transOut.active = True
                e.transOut.atEnd = True
                e.stepAnimationForward()
                e.transOut.reset.assert_called_once_with(active=False)
                self.assertTrue(e.wordDropDone)
