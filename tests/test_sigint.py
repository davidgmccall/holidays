import ast
import pathlib
import unittest
from unittest.mock import Mock

ROOT = pathlib.Path(__file__).resolve().parents[1]


class SignalShutdownTests(unittest.TestCase):
    def test_signal_handler_does_not_touch_tk(self):
        tree = ast.parse((ROOT / "display.py").read_text())
        handler = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_requestShutdown")
        body = ast.unparse(handler)
        self.assertNotIn("self.root", body)
        self.assertIn("self._shutdown_requested = True", body)

    def test_sigint_is_registered_to_request_shutdown(self):
        src = (ROOT / "display.py").read_text()
        self.assertIn("signal.signal(signal.SIGINT, self._requestShutdown)", src)
        self.assertIn("self.root.after(100, self._checkShutdown)", src)

    def test_timer_calls_quit_after_signal(self):
        tree = ast.parse((ROOT / "display.py").read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and any(x.name == "_checkShutdown" for x in n.body if isinstance(x, ast.FunctionDef)))
        ns = {}
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_checkShutdown")
        exec(compile(ast.Module(body=[method], type_ignores=[]), '<test>', 'exec'), ns)
        obj = Mock()
        obj._shutdown_requested = True
        ns['_checkShutdown'](obj)
        obj.quit.assert_called_once_with()

if __name__ == "__main__":
    unittest.main()
