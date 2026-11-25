import ast
import unittest
from pathlib import Path
from unittest.mock import patch
from element.display import DisplayElement


class ButtonCreationTests(unittest.TestCase):
    def test_width_normalization_and_button_configuration(self):
        class FakeButton:
            def __init__(self, parent, **kwargs):
                self.parent, self.kwargs = parent, kwargs
        element = object.__new__(DisplayElement)
        with patch("tkinter.Button", FakeButton):
            self.assertEqual(element._createButton("parent", "45", "Test"), 100)
            self.assertEqual(element.button.kwargs["text"], "Test")
            self.assertEqual(element._createButton("parent", 180, "Other"), 180)
            self.assertEqual(element.button.kwargs["text"], "Other")

    def test_all_element_buttons_use_shared_creation(self):
        root = Path(__file__).resolve().parents[1] / "element"
        for name in ("image", "until", "text", "test", "video"):
            with self.subTest(element=name):
                tree = ast.parse((root / f"{name}_display.py").read_text())
                methods = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "getButton"]
                self.assertEqual(len(methods), 1)
                calls = [node for node in ast.walk(methods[0]) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
                self.assertIn("_createButton", [node.func.attr for node in calls])

    def test_video_keeps_video_preview_and_others_keep_image_preview(self):
        root = Path(__file__).resolve().parents[1] / "element"
        for name in ("image", "until", "text", "test", "video"):
            with self.subTest(element=name):
                tree = ast.parse((root / f"{name}_display.py").read_text())
                method = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "getButton")
                attrs = [node.func.attr for node in ast.walk(method) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
                self.assertIn("setButtonVideo" if name == "video" else "setButtonImage", attrs)
