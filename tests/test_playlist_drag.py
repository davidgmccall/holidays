import unittest
from unittest.mock import Mock
from types import SimpleNamespace
from display import Display
from global_vars import Vars
from list_button_box import ListButtonBox

class PlaylistDragTests(unittest.TestCase):
    def test_long_move_and_history(self):
        c = Display.__new__(Display)
        c.displayElements = list('abcd')
        c.displayIndex = 0
        c.animate = False
        c.setAnimation = Mock()
        c.setDisplayElement = lambda i: setattr(c, 'displayIndex', i)
        c.setDisplayElementUpdateUndo = c.setDisplayElement
        c.inSaveUndo = False
        c.cancelUndo = False
        c.appendUndo = Mock()
        c.reorderPlaylist(1, 3)
        self.assertEqual(c.displayElements, list('acdb'))
        c.appendUndo.assert_called_once_with((1, Vars.UNDO_MOVE, 3))
        c.undos = [(1, Vars.UNDO_MOVE, 3)]
        c.undosIndex = 0
        c._Display__do('UNDO')
        self.assertEqual(c.displayElements, list('abcd'))
        c.undosIndex = 0
        c._Display__do('REDO')
        self.assertEqual(c.displayElements, list('acdb'))
        c.reorderPlaylist(3, 0)
        self.assertEqual(c.displayElements, list('bacd'))
        c.reorderPlaylist(0, 0)
        c.reorderPlaylist(-1, 2)
        self.assertEqual(c.displayElements, list('bacd'))

    def test_click_drag_and_cancel(self):
        box = object.__new__(ListButtonBox)
        box._create_drag_preview = Mock()
        box.canv = Mock()
        box.canv.winfo_rooty.return_value = 0
        box.canv.winfo_height.return_value = 300
        box.buttons = Mock()
        rows = [Mock() for _ in range(3)]
        for i, row in enumerate(rows):
            row.winfo_rootx.return_value = 10
            row.winfo_rooty.return_value = i * 100
            row.winfo_height.return_value = 100
            row.winfo_width.return_value = 100
        box.buttons.winfo_children.return_value = rows
        reorder = Mock()
        box.bind_drag(rows[0], 0, reorder)
        callbacks = dict(call.args for call in rows[0].bind.call_args_list)
        press = callbacks['<ButtonPress-1>']
        motion = callbacks['<B1-Motion>']
        release = callbacks['<ButtonRelease-1>']
        start = SimpleNamespace(y_root=50, x=20, y=50)
        end = SimpleNamespace(y_root=250, x=20, y=250)
        press(start); release(start)
        rows[0].invoke.assert_called_once()
        press(start); motion(end)
        preview = box._create_drag_preview.return_value
        preview.geometry.assert_called_with("100x100+22+200")
        preview.deiconify.assert_called_once()
        release(end)
        preview.destroy.assert_called_once()
        reorder.assert_called_once_with(0, 2)
        press(start); motion(end); release(SimpleNamespace(y_root=400))
        reorder.assert_called_once_with(0, 2)

    def test_drag_over_gap_does_not_reorder(self):
        box = object.__new__(ListButtonBox)
        box._create_drag_preview = Mock()
        box.canv = Mock()
        box.canv.winfo_rooty.return_value = 0
        box.canv.winfo_height.return_value = 300
        box.buttons = Mock()
        row = Mock()
        row.winfo_rootx.return_value = 0
        row.winfo_rooty.return_value = 0
        row.winfo_height.return_value = 50
        row.winfo_width.return_value = 100
        box.buttons.winfo_children.return_value = [row]
        reorder = Mock()
        box.bind_drag(row, 0, reorder)
        callbacks = dict(call.args for call in row.bind.call_args_list)
        callbacks['<ButtonPress-1>'](SimpleNamespace(y_root=20, x=20, y=20))
        callbacks['<B1-Motion>'](SimpleNamespace(y_root=150))
        callbacks['<ButtonRelease-1>'](SimpleNamespace(y_root=150))
        reorder.assert_not_called()
        row.invoke.assert_not_called()
        box._create_drag_preview.return_value.destroy.assert_called_once()
