"""Headless regression coverage for Tk dialog and list widgets."""
import unittest
from unittest.mock import MagicMock, patch

from dialog.display import Dialog
from dialog.number import NumberDialog
from dialog.text import TextDialog
from list_button_box import ListButtonBox


class DialogWidgetCoverageTests(unittest.TestCase):
    def test_dialog_initialization_and_buttonbox(self):
        parent = MagicMock()
        parent.winfo_rootx.return_value = 100
        parent.winfo_rooty.return_value = 200
        with patch('dialog.display.Toplevel.__init__'), patch('dialog.display.Frame') as frame, patch('dialog.display.Button') as button, patch.object(Dialog, 'transient'), patch.object(Dialog, 'title') as title, patch.object(Dialog, 'grab_set'), patch.object(Dialog, 'protocol') as protocol, patch.object(Dialog, 'geometry') as geometry, patch.object(Dialog, 'wait_window'), patch.object(Dialog, 'focus_set'), patch.object(Dialog, 'bind') as bind:
            dialog = Dialog(parent, title='Holiday', text='Hi')
        self.assertEqual(dialog.text, 'Hi')
        title.assert_called_once_with('Holiday')
        geometry.assert_called_once_with('+150+250')
        self.assertEqual(button.call_count, 2)
        self.assertEqual(bind.call_count, 2)
        protocol.assert_called_once()
        frame.return_value.pack.assert_called()

    def test_dialog_without_title(self):
        with patch('dialog.display.Toplevel.__init__'), patch('dialog.display.Frame'), patch('dialog.display.Button'), patch.object(Dialog, 'transient'), patch.object(Dialog, 'title') as title, patch.object(Dialog, 'grab_set'), patch.object(Dialog, 'protocol'), patch.object(Dialog, 'geometry'), patch.object(Dialog, 'wait_window'), patch.object(Dialog, 'focus_set'), patch.object(Dialog, 'bind'):
            Dialog(MagicMock())
        title.assert_not_called()

    def test_ok_rejected_keeps_focus(self):
        dialog = object.__new__(Dialog)
        dialog.initial_focus = MagicMock()
        with patch.object(Dialog, 'validate', return_value=False), patch.object(Dialog, 'withdraw') as withdraw:
            Dialog.ok(dialog)
        dialog.initial_focus.focus_set.assert_called_once()
        withdraw.assert_not_called()

    def test_ok_accepted_applies_and_cancels(self):
        dialog = object.__new__(Dialog)
        with patch.object(Dialog, 'validate', return_value=True), patch.object(Dialog, 'withdraw') as withdraw, patch.object(Dialog, 'update_idletasks') as idle, patch.object(Dialog, 'apply') as apply, patch.object(Dialog, 'cancel') as cancel:
            Dialog.ok(dialog)
        withdraw.assert_called_once()
        idle.assert_called_once()
        apply.assert_called_once()
        cancel.assert_called_once()

    def test_cancel_and_default_hooks(self):
        dialog = object.__new__(Dialog)
        dialog.parent = MagicMock()
        with patch.object(Dialog, 'destroy') as destroy:
            Dialog.cancel(dialog)
        dialog.parent.focus_set.assert_called_once()
        destroy.assert_called_once()
        self.assertEqual(Dialog.validate(dialog), 1)
        self.assertIsNone(Dialog.apply(dialog))
        self.assertIsNone(Dialog.body(dialog, MagicMock()))

    def test_text_dialog_prefill_and_apply(self):
        dialog = object.__new__(TextDialog)
        dialog.text = 'Existing'
        with patch('dialog.text.Label'), patch('dialog.text.Entry') as entry:
            result = TextDialog.body(dialog, MagicMock())
        self.assertIs(result, entry.return_value)
        entry.return_value.delete.assert_called_once()
        entry.return_value.insert.assert_called_once_with(0, 'Existing')
        dialog.entry.get.return_value = 'Changed'
        TextDialog.apply(dialog)
        self.assertEqual(dialog.text, 'Changed')

    def test_text_dialog_empty_prefill(self):
        dialog = object.__new__(TextDialog)
        dialog.text = None
        with patch('dialog.text.Label'), patch('dialog.text.Entry') as entry:
            TextDialog.body(dialog, MagicMock())
        entry.return_value.insert.assert_not_called()

    def test_number_dialog_defaults_and_body(self):
        parent = MagicMock()
        parent.winfo_width.return_value = 300
        with patch('dialog.number.IntVar') as intvar, patch('dialog.number.Dialog.__init__') as init:
            dialog = NumberDialog(parent, 42)
        intvar.return_value.set.assert_called_once_with(42)
        self.assertEqual(init.call_count, 1)
        self.assertIs(init.call_args.args[1], parent)
        self.assertIsNone(init.call_args.args[2])
        self.assertEqual((dialog.from_, dialog.to), (1, 2000))
        dialog.parent = parent
        with patch('dialog.number.Label'), patch('dialog.number.Scale') as scale:
            result = NumberDialog.body(dialog, MagicMock())
        self.assertIs(result, scale.return_value)
        self.assertEqual(scale.call_args.kwargs['length'], 200)
        scale.return_value.get.return_value = 17
        NumberDialog.apply(dialog)
        self.assertEqual(dialog.value, 17)

    def test_number_dialog_custom_bounds(self):
        with patch('dialog.number.IntVar'), patch('dialog.number.Dialog.__init__'):
            dialog = NumberDialog(MagicMock(), 5, from_=0, to=10)
        self.assertEqual((dialog.from_, dialog.to), (0, 10))

    def test_list_button_box_setup_and_resize(self):
        parent = MagicMock()
        with patch('list_button_box.Frame.__init__'), patch('list_button_box.Scrollbar') as scrollbar, patch('list_button_box.Canvas') as canvas, patch('list_button_box.Frame') as frame:
            widget = ListButtonBox(parent, 120, 80)
        self.assertIs(widget.parent, parent)
        self.assertEqual(canvas.call_args.kwargs['width'], 120)
        self.assertEqual(canvas.call_args.kwargs['height'], 80)
        self.assertTrue(frame.called)
        widget.buttons.winfo_reqwidth.return_value = 30
        widget.buttons.winfo_reqheight.return_value = 50
        widget.canv.winfo_width.return_value = 120
        widget.yscrlbr.__getitem__.return_value = '12'
        child = MagicMock()
        widget.buttons.winfo_children.return_value = [child]
        widget._configure_buttons()
        child.config.assert_called_with(width=103)

    def test_list_scroll_selects_one_button(self):
        widget = object.__new__(ListButtonBox)
        widget.buttons = MagicMock()
        widget.canv = MagicMock()
        a, b, c = MagicMock(), MagicMock(), MagicMock()
        widget.buttons.winfo_children.return_value = [a, b, c]
        widget.scroll_to(1)
        widget.canv.yview_moveto.assert_called_once_with(1 / 3)
        self.assertEqual(b.config.call_args.kwargs['relief'], 'ridge')
        self.assertEqual(a.config.call_args.kwargs['relief'], 'raised')
        self.assertEqual(c.config.call_args.kwargs['relief'], 'raised')

    def test_list_scroll_empty_and_error(self):
        widget = object.__new__(ListButtonBox)
        widget.buttons = MagicMock()
        widget.canv = MagicMock()
        widget.buttons.winfo_children.return_value = []
        widget.scroll_to(0)
        widget.canv.yview_moveto.assert_not_called()
        widget.buttons.winfo_children.side_effect = RuntimeError('broken widget')
        with patch('list_button_box.print_exception') as log:
            widget.scroll_to(0)
        log.assert_called_once()
