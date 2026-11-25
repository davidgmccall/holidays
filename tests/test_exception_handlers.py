import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class ExceptionHandlerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / "display.py").read_text()
        cls.tree = ast.parse(cls.source)

    def test_logged_exceptions_do_not_catch_base_exceptions(self):
        lines = self.source.splitlines(keepends=True)
        for handler in ast.walk(self.tree):
            if isinstance(handler, ast.ExceptHandler):
                body = "".join(lines[handler.lineno - 1:handler.end_lineno])
                if "print_exception(" in body:
                    self.assertIsNotNone(handler.type, f"bare handler on line {handler.lineno}")
                    self.assertIsInstance(handler.type, ast.Name)
                    self.assertEqual(handler.type.id, "Exception")

    def test_playlist_contract_remains_in_place(self):
        self.assertIn("should_advance_playlist", self.source)
        self.assertNotIn("advance_to_renderable", self.source)

    def test_display_source_compiles(self):
        compile(self.source, str(ROOT / "display.py"), "exec")
