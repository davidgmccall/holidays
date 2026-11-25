import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ExceptionCleanupTests(unittest.TestCase):
    def test_changed_modules_compile(self):
        for path in ("display.py", "holiday_display.py", "syncer/syncer.py", "list_button_box.py", "load_hol_json/load_hol_json.py"):
            with self.subTest(path=path):
                compile((ROOT / path).read_text(), str(ROOT / path), "exec")

    def test_no_bare_handlers_in_updated_modules(self):
        for path in ("display.py", "holiday_display.py", "syncer/syncer.py", "list_button_box.py", "load_hol_json/load_hol_json.py"):
            with self.subTest(path=path):
                tree = ast.parse((ROOT / path).read_text())
                handlers = [n for n in ast.walk(tree) if isinstance(n, ast.ExceptHandler)]
                self.assertTrue(all(n.type is not None for n in handlers))

    def test_specific_date_and_font_fallbacks(self):
        trees = [ast.parse((ROOT / name).read_text()) for name in ("display.py", "legacy_import.py")]
        handlers = [n for tree in trees for n in ast.walk(tree) if isinstance(n, ast.ExceptHandler)]
        names = [ast.unparse(n.type) for n in handlers]
        self.assertGreaterEqual(names.count("(ValueError, TypeError, OverflowError)"), 2)
        self.assertIn("ValueError", names)

    def test_no_playlist_advancement_change(self):
        text = (ROOT / "playback_completion.py").read_text()
        self.assertNotIn("advance_to_renderable", text)
