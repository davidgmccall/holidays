import unittest
from unittest.mock import patch
import tkinter as tk
from PIL import ImageFont
from dialog.font import FontDialog, font_name
from element import TextDisplayElement


class FontDialogInteractionTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        self.regular = ImageFont.truetype('DejaVuSans.ttf', 16).path
        self.bold = ImageFont.truetype('DejaVuSans-Bold.ttf', 16).path
        self.element = TextDisplayElement('Hello', fontPath=self.regular)

    def exercise(self, action):
        # Run the real widget setup, replacing only the final modal wait.
        def interact(win):
            action(dialog)
        dialog = FontDialog.__new__(FontDialog)
        with patch.object(self.root, 'wait_window', side_effect=interact), patch.object(tk.Toplevel, 'wait_visibility'):
            dialog.__init__(self.root, self.element, [self.bold, self.regular, self.bold])
        return dialog

    def test_filter_and_accept(self):
        def action(d):
            self.assertEqual(len(d.entries), 2)
            self.assertEqual(d.selected, self.regular)
            self.assertEqual(str(d.ok.cget('state')), 'normal')
            d.search.set('NO SUCH FONT')
            self.assertEqual(d.visible, [])
            self.assertEqual(str(d.ok.cget('state')), 'disabled')
            d.accept()
            self.assertIsNone(d.value)
            d.search.set('bOlD')
            self.assertEqual(d.selected, self.bold)
            self.assertEqual(str(d.ok.cget('state')), 'normal')
            d.accept()
        d = self.exercise(action)
        self.assertEqual(d.value, self.bold)
        self.assertEqual(self.element.fontPath, self.regular)

    def test_preview_failure_and_cancel(self):
        def action(d):
            with patch('dialog.font.render_preview', side_effect=OSError('invalid font')):
                d.changed()
            self.assertIn('invalid font', d.status.cget('text'))
            self.assertEqual(str(d.ok.cget('state')), 'disabled')
            d.accept()
            d.changed()
            self.assertEqual(str(d.ok.cget('state')), 'normal')
            d.window.destroy()
        self.assertIsNone(self.exercise(action).value)

    def test_font_name_fallback(self):
        self.assertEqual(font_name('/missing/MyFont.ttf'), 'MyFont')
