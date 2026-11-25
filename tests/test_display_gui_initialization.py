"""Exercise real Tk startup without installing process signal handlers."""
import unittest
import tkinter as tk
from unittest.mock import patch
from controller_fixtures import Display, Vars


class DisplayInitializationTests(unittest.TestCase):
    def test_window_modes(self):
        for fullscreen in (False, True):
            with self.subTest(fullscreen=fullscreen):
                try:
                    root = tk.Tk()
                except tk.TclError as exc:
                    self.skipTest(str(exc))
                old_edit = Vars.EDITMODE
                try:
                    root.withdraw()
                    with patch('display.signal.signal') as signals:
                        controller = Display(root, fullscreen=fullscreen, autoSunSetRise=False)
                    self.assertEqual(signals.call_count, 5)
                    self.assertEqual(controller.canvas.winfo_exists(), 1)
                    self.assertEqual(controller.wordsPerLine.get(), False)
                    self.assertEqual(controller.transInSteps, controller.numPixelsX)
                    self.assertEqual(controller.transOutSteps, controller.numPixelsX)
                    labels = [controller.menu.entrycget(i, 'label')
                              for i in range(1, controller.menu.index('end') + 1)]
                    self.assertEqual(labels, ['File', 'Edit', 'Text', 'Image', 'Video',
                                              'Until', 'Color', 'Animation', 'Transitions', 'Help'])
                    for i in range(3, 7):
                        self.assertEqual(controller.menu.entrycget(i, 'state'), 'disabled')
                    for event in ('<Button-1>', '<B1-Motion>', '<ButtonRelease-1>', '<Configure>'):
                        self.assertTrue(controller.canvas.bind(event))
                    self.assertEqual(root.title(), 'Holiday Display')
                    self.assertEqual(controller.menuShown, not fullscreen)
                    self.assertEqual(str(root.cget('menu')), str(controller.blankMenu if fullscreen else controller.menu))
                    self.assertEqual(controller.displayIndex, 0)
                    self.assertEqual(len(controller.displayElements), 1)
                    self.assertIsNotNone(controller._shutdown_check_job)
                    controller.quit()
                    self.assertIsNone(controller._shutdown_check_job)
                finally:
                    root.destroy()
                    Vars.EDITMODE = old_edit
