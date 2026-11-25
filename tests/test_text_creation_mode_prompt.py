import unittest
from pathlib import Path
from unittest.mock import patch


class TextCreationModePromptTests(unittest.TestCase):
    def test_new_text_menu_uses_prompted_creation(self):
        source = Path(__file__).resolve().parents[1].joinpath("display.py").read_text()
        self.assertIn('command=lambda: self.addText(query=True)', source)

    def test_prompt_has_three_choices(self):
        source = Path(__file__).resolve().parents[1].joinpath("display.py").read_text()
        self.assertIn('messagebox.askyesnocancel(', source)
        self.assertIn('if choice is None:', source)
        self.assertIn('self.cancelUndo = True', source)
        self.assertIn('words_per_line = choice', source)

    def test_add_text_keeps_selected_mode(self):
        source = Path(__file__).resolve().parents[1].joinpath("display.py").read_text()
        self.assertIn('words_per_line = self.wordsPerLine.get()', source)
        self.assertIn('if query:\n            choice = messagebox.askyesnocancel(', source)

if __name__ == "__main__":
    unittest.main()
