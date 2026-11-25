"""Regression tests for reporting, drag previews and sync cancellation."""
import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from threading import Event

import print_exception as errors
from global_vars import Vars
from list_button_box import ListButtonBox
from syncer.syncer import Syncer


class ReportingTests(unittest.TestCase):
    def test_long_and_unassigned_locals(self):
        def report():
            long_value = 'A' * 3000 + 'B' * 3000
            try:
                raise ValueError('failure')
            except ValueError:
                errors.print_exception('caller')
            unused = None

        def caller():
            report()

        with patch.multiple(Vars, DEBUG=True, TRACE=False, IGNORE=[]), \
                patch.object(errors, 'print_exception_count', 0), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            caller()
        text = output.getvalue()
        self.assertIn('A' * 2045 + '...' + 'B' * 2045, text)
        self.assertIn('unused=???', text)
        self.assertRegex(text, r'Exception: report<caller>#\d+#\d+')


    def test_named_caller_beyond_immediate_parent(self):
        def report():
            try:
                raise ValueError('failure')
            except ValueError:
                errors.print_exception('outer')

        def middle():
            report()

        def outer():
            middle()

        with patch.multiple(Vars, DEBUG=True, TRACE=False, IGNORE=[]), \
                patch.object(errors, 'print_exception_count', 0), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            outer()
        self.assertRegex(output.getvalue(), r'Exception: report<outer>#\d+#\d+')


class DragTests(unittest.TestCase):
    def test_preview_copies_row_options(self):
        box = object.__new__(ListButtonBox)
        row = Mock()
        row.cget.side_effect = lambda key: key + '-value'
        with patch('list_button_box.Toplevel') as top, patch('list_button_box.Label') as label:
            preview = box._create_drag_preview(row)
        top.assert_called_once_with(row)
        preview.withdraw.assert_called_once()
        preview.overrideredirect.assert_called_once_with(True)
        preview.attributes.assert_called_once_with('-topmost', True)
        self.assertEqual(label.call_args.kwargs['image'], 'image-value')
        self.assertEqual(label.call_args.kwargs['text'], 'text-value')
        label.return_value.pack.assert_called_once()

    def test_drag_threshold_autoscroll_and_destroy(self):
        box = object.__new__(ListButtonBox)
        box.canv = Mock()
        box.canv.winfo_rooty.return_value = 0
        box.canv.winfo_height.return_value = 100
        box.buttons = Mock()
        row = Mock()
        for name, value in [('rootx', 0), ('rooty', 0), ('width', 100), ('height', 100)]:
            getattr(row, 'winfo_' + name).return_value = value
        box.buttons.winfo_children.return_value = [row]
        box._create_drag_preview = Mock()
        reorder = Mock()
        box.bind_drag(row, 0, reorder)
        callbacks = {c.args[0]: c.args[1] for c in row.bind.call_args_list}
        press, motion, release = (callbacks[k] for k in ('<ButtonPress-1>', '<B1-Motion>', '<ButtonRelease-1>'))
        event = lambda y: SimpleNamespace(y_root=y, y=y, x=10)
        motion(event(50))
        press(event(50)); motion(event(52))
        box._create_drag_preview.assert_not_called()
        release(event(110))
        row.invoke.assert_not_called()
        press(event(50)); motion(event(5))
        box.canv.yview_scroll.assert_called_with(-1, 'units')
        motion(event(95))
        box.canv.yview_scroll.assert_called_with(1, 'units')
        release(event(95))
        reorder.assert_not_called()
        press(event(50)); motion(event(5))
        callbacks['<Destroy>'](None)
        self.assertEqual(box._create_drag_preview.return_value.destroy.call_count, 2)


class SyncTests(unittest.TestCase):
    def test_simulated_right_waits_for_left(self):
        syncer = Syncer(False, simulate=True)
        stop = Mock()
        stop.is_set.return_value = False
        stop.wait.return_value = False
        done = Event()
        with patch('syncer.syncer.os.path.isdir', side_effect=[False, True, True, False]), \
                patch('syncer.syncer.os.makedirs') as mkdir, patch('syncer.syncer.os.rmdir') as rmdir:
            syncer._syncSimulateRight(done, stop)
        self.assertTrue(done.is_set())
        self.assertEqual(stop.wait.call_count, 2)
        mkdir.assert_called_once_with(Vars.SIMULATE_RIGHT, exist_ok=True)
        rmdir.assert_called_once_with(Vars.SIMULATE_RIGHT)

    def test_simulated_right_cancel_after_acknowledgement(self):
        for already_stopped in (True, False):
            with self.subTest(already_stopped=already_stopped):
                syncer = Syncer(False, simulate=True)
                stop = Mock()
                stop.is_set.return_value = already_stopped
                stop.wait.return_value = True
                done = Event()
                with patch('syncer.syncer.os.path.isdir', return_value=True), \
                        patch('syncer.syncer.os.makedirs'), patch('syncer.syncer.os.rmdir') as rmdir:
                    syncer._syncSimulateRight(done, stop)
                self.assertFalse(done.is_set())
                rmdir.assert_not_called()
                self.assertEqual(stop.wait.call_count, int(not already_stopped))

    def test_stop_real_sync_does_not_remove_simulation_directory(self):
        with patch('syncer.syncer.LED', create=True), patch('syncer.syncer.Button', create=True):
            syncer = Syncer(False, simulate=False)
        with patch('syncer.syncer.os.rmdir') as remove:
            syncer.stop()
        remove.assert_not_called()
