import unittest
from unittest.mock import Mock, call, patch
from tkinter import TclError
from display import Display
from syncer.syncer import Syncer


class LifecycleTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.root = Mock()
        c.syncer = Mock()
        c.job = 'poll'
        c._shutdown_check_job = 'shutdown'
        return c

    def test_cancel_failure_does_not_interrupt_shutdown(self):
        c = self.controller()
        c.root.after_cancel.side_effect = [TclError('gone'), None]
        c.quit()
        self.assertEqual(c.root.after_cancel.call_args_list,
                         [call('shutdown'), call('poll')])
        c.syncer.stop.assert_called_once()
        c.root.quit.assert_called_once()
        self.assertIsNone(c.job)
        self.assertIsNone(c._shutdown_check_job)

    def test_sync_failure_still_exits_event_loop(self):
        c = self.controller()
        c.syncer.stop.side_effect = TypeError('failure')
        with self.assertRaises(TypeError):
            c.quit()
        c.root.quit.assert_called_once()

    def test_poll_does_not_restart_during_shutdown(self):
        c = self.controller()
        c._shutting_down = True
        c.poll()
        self.assertEqual(c.root.mock_calls, [])

    def test_stop_joins_worker_before_cleanup(self):
        for alive in (True, False):
            with self.subTest(alive=alive), patch('syncer.syncer.os.rmdir') as remove:
                sync = Syncer(True, simulate=True)
                worker = Mock()
                worker.is_alive.return_value = alive
                sync._Syncer__thread = worker
                sync.stop()
                worker.join.assert_called_once_with(timeout=0.1)
                self.assertEqual(sync.syncing(), alive)
                self.assertEqual(remove.call_count, int(not alive))
                with patch('syncer.syncer.Thread') as thread:
                    sync.sync()
                    thread.assert_not_called()
