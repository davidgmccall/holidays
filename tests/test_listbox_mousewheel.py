import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call
from list_button_box import ListButtonBox


class ListboxMousewheelTests(unittest.TestCase):
    def test_linux_and_mousewheel_events(self):
        box = object.__new__(ListButtonBox)
        box.canv = Mock()
        for num, delta in [(4, 0), (5, 0), (0, 120), (0, -240), (0, 1), (0, 0)]:
            self.assertEqual(box._on_mousewheel(SimpleNamespace(num=num, delta=delta)), 'break')
        self.assertEqual(box.canv.yview_scroll.call_args_list, [
            call(-1, 'units'), call(1, 'units'), call(-1, 'units'),
            call(2, 'units'), call(-1, 'units')])

    def test_row_bindings_are_local(self):
        box = object.__new__(ListButtonBox)
        row = Mock()
        box.bind_drag(row, 0, Mock())
        for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
            row.bind.assert_any_call(sequence, box._on_mousewheel)
        row.bind_all.assert_not_called()
