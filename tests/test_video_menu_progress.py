"""Live video progress is independent of menu redraws."""
import unittest
import tkinter as tk
from unittest.mock import Mock
from list_button_box import ListButtonBox
from controller_fixtures import Display
from element.video_display import VideoDisplayElement


class VideoMenuProgressTests(unittest.TestCase):
    def test_live_counter_and_visibility(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        c = Display.__new__(Display)
        c.root = root
        c.menu = tk.Menu(root)
        c.menu.add_command(label='Video')
        c.blankMenu = tk.Menu(root)
        c.menuShown = True
        c.editMode = False
        root.geometry("320x240")
        c.workspace = tk.Frame(root)
        c.workspace.pack(fill="both", expand=True)
        c.canvas = tk.Canvas(c.workspace, width=100, height=180)
        c.canvas.pack(side="left", fill="both", expand=True)
        pane = tk.Frame(c.workspace)
        pane.pack(side="right", fill="both")
        c.listbox = ListButtonBox(pane, width=180, height=180)
        c.videoProgress = tk.Label(pane)
        root.update()
        geometry = (c.canvas.winfo_rooty(), c.canvas.winfo_height(), c.canvas.winfo_width())
        for i in range(40):
            tk.Label(c.listbox.buttons, text=f"Row {i}").pack()
        v = Mock(spec=VideoDisplayElement)
        v.currentRepeat, v.curIndex, v.startIndex, v.stopIndex = 0, 10, 10, 110
        c.displayElements, c.displayIndex = [v], 0
        for i in range(30):
            v.curIndex = 10 + i
            c._updateVideoProgress(v)
            self.assertEqual(c.videoProgress.cget('text'), f'Video (1: {i} of 100)')
        self.assertEqual(c.videoProgress.winfo_manager(), 'place')
        root.update()
        y = c.videoProgress.winfo_rooty()
        c.listbox.canv.yview_moveto(1)
        root.update()
        self.assertGreater(c.listbox.canv.yview()[0], 0)
        self.assertTrue(c.videoProgress.winfo_viewable())
        self.assertEqual(c.videoProgress.winfo_rooty(), y)
        self.assertGreaterEqual(y, c.listbox.canv.winfo_rooty())
        self.assertEqual(geometry, (c.canvas.winfo_rooty(), c.canvas.winfo_height(), c.canvas.winfo_width()))
        c.fullscreenClick(None)
        self.assertEqual(c.videoProgress.winfo_manager(), '')
        v.curIndex = 50
        v.currentRepeat = 1
        c._updateVideoProgress(v)
        self.assertEqual(c.videoProgress.cget('text'), 'Video (1: 29 of 100)')
        c.fullscreenClick(None)
        self.assertEqual(c.videoProgress.cget('text'), 'Video (2: 40 of 100)')
        self.assertEqual(c.videoProgress.winfo_manager(), 'place')
        c._updateVideoProgress(object())
        self.assertEqual(c.videoProgress.winfo_manager(), '')
        self.assertEqual(c.menu.entrycget(1, 'label'), 'Video')
