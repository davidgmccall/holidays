"""Guard against reintroducing unused element-local Tk image references."""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class UnusedElementFieldsTests(unittest.TestCase):
    def test_no_unused_photo_image_in_elements(self):
        for name in ("test_display.py", "text_display.py"):
            tree = ast.parse((ROOT / "element" / name).read_text())
            fields = [n for n in ast.walk(tree)
                      if isinstance(n, ast.Attribute)
                      and isinstance(n.value, ast.Name)
                      and n.value.id == "self" and n.attr == "photoImage"]
            self.assertEqual(fields, [], name)

    def test_controller_retains_photo_image_reference(self):
        tree = ast.parse((ROOT / "display.py").read_text())
        self.assertTrue(any(isinstance(n, ast.Attribute) and n.attr == "photoImage"
                            for n in ast.walk(tree)))

    def test_text_element_keeps_render_invalidation(self):
        tree = ast.parse((ROOT / "element" / "text_display.py").read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "TextDisplayElement")
        for name in ("setText", "setAdjHeightText"):
            method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)
            self.assertTrue(any(isinstance(n, ast.Call)
                                and isinstance(n.func, ast.Attribute)
                                and n.func.attr == "_invalidateTextImage"
                                for n in ast.walk(method)))
        helper = next(n for n in cls.body if isinstance(n, ast.FunctionDef)
                      and n.name == "_invalidateTextImage")
        self.assertTrue(any(isinstance(n, ast.Attribute) and n.attr == "image"
                            and isinstance(n.ctx, ast.Store) for n in ast.walk(helper)))
