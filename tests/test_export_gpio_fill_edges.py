"""Regression tests for export exhaustion and optional hardware imports."""
import runpy
import string
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace, ModuleType
from unittest.mock import Mock, patch
from PIL import Image
from display import Display
from element.image_display import ImageDisplayElement
from global_vars import Vars
import drawing_tools


class FinalEdges(unittest.TestCase):
    def test_export_exhausted_letters_preserves_all_existing_files(self):
        c = Display.__new__(Display)
        c.animate = False
        c.setAnimation = Mock()
        c.lastExportDirName = None
        c.file = 'holiday.hol'
        c.displayElements = [ImageDisplayElement(data=Image.new('RGB', (2, 2), 'red'))]
        with TemporaryDirectory() as folder:
            root = Path(folder)
            existing = [root / f'holiday.1{s}.png' for s in ['', *string.ascii_letters, '-1']]
            for path in existing:
                path.write_bytes(b'existing')
            with patch('display.askdirectory', return_value=folder):
                c.exportImages()
            with Image.open(root / 'holiday.1-2.png') as image:
                self.assertEqual(image.getpixel((0, 0)), (255, 0, 0))
            self.assertTrue(all(p.read_bytes() == b'existing' for p in existing))

    def test_optional_gpio_imports(self):
        gpio = ModuleType('gpiozero')
        gpio.LED = Mock()
        gpio.Button = Mock()
        with patch.dict(sys.modules, {'gpiozero': gpio}), patch.object(Vars, 'SIMULATE', True):
            for module in ('syncer/syncer.py', 'holiday_display.py'):
                Vars.SIMULATE = True
                namespace = runpy.run_path(module)
                self.assertFalse(Vars.SIMULATE)
                if module.startswith('syncer'):
                    self.assertIs(namespace['LED'], gpio.LED)

    def test_fill_handles_pixel_assignment_failure(self):
        # A mapping-like pixel accessor that fails when writing.
        pixels = unittest.mock.MagicMock()
        pixels.__getitem__.return_value = (0, 0, 0)
        pixels.__setitem__.side_effect = IndexError('pixel unavailable')
        image = Mock()
        image.load.return_value = pixels
        drawing_tools.fill(image, 0, 0, '#ff0000')
        pixels.__setitem__.assert_called_once_with((0, 0), (255, 0, 0))
