import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class ShutdownTests(unittest.TestCase):
    def test_sync_worker_is_daemon_and_wait_is_interruptible(self):
        src = (ROOT / 'syncer' / 'syncer.py').read_text()
        self.assertIn('self.__thread.daemon = True', src)
        self.assertIn('stop.wait(Vars.SIMULATE_WAIT)', src)
        self.assertNotIn('time.sleep(Vars.SIMULATE_WAIT)', src)

    def test_quit_cancels_poll_before_exiting(self):
        tree = ast.parse((ROOT / 'display.py').read_text())
        method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'quit')
        src = ast.unparse(method)
        self.assertLess(src.index('after_cancel'), src.index('self.root.quit()'))
        self.assertIn('self.syncer.stop()', src)
        self.assertIn('_shutting_down', src)

    def test_tk_window_destroyed_after_mainloop(self):
        src = (ROOT / 'holiday_display.py').read_text()
        self.assertIn('finally:\n        root.destroy()', src)

if __name__ == '__main__':
    unittest.main()
