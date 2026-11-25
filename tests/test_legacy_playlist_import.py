"""Regression tests for importing legacy text playlists and relative images."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from PIL import Image
from controller_fixtures import media_controller

from global_vars import Vars
from element.text_display import TextDisplayElement
from element.until_display import UntilDisplayElement


class LegacyPlaylistImportTests(unittest.TestCase):
    def controller(self):
        c = media_controller()
        c.lastImport = None
        c.fontIndex = Mock(); c.fontIndex.get.return_value = 0
        c.fontAntiAliasing = Mock(); c.fontAntiAliasing.get.return_value = True
        return c

    def test_text_and_countdown_import(self):
        c = self.controller()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'legacy.txt'
            p.write_text('# comment\n\nTXT:FF0000:000000:5:Hello # comment\nuntil:16777215:0000000:8:2026-12-25\nuntil:FFFFFF:000000:9:invalid\nTXT:16711680:0000000:6:World\n')
            with p.open() as f, patch('display.askopenfile', return_value=f):
                c.importFile()
                self.assertTrue(f.closed)
        self.assertEqual(len(c.displayElements), 4)
        a,b,e,g = c.displayElements
        self.assertIsInstance(a, TextDisplayElement)
        self.assertEqual(a.data, 'Hello')
        self.assertEqual(a.duration, 5)
        self.assertIsInstance(b, UntilDisplayElement)
        self.assertEqual((b.data.month,b.data.day),(12,25))
        self.assertIsInstance(e, UntilDisplayElement)
        self.assertEqual(g.data, 'World')
        c.setDisplayElement.assert_called_with(0)

    def test_relative_images_and_missing_images(self):
        for prefix in ('snow:x:7:', '7:'):
            with self.subTest(prefix=prefix), tempfile.TemporaryDirectory() as d:
                c = self.controller()
                for name,size in [('wide.png',(24,4)),('tall.png',(4,24)),('small.png',(4,2))]:
                    Image.new('RGB',size,'red').save(Path(d)/name)
                p = Path(d)/'legacy.txt'
                p.write_text(''.join(prefix+n+'\n' for n in ('wide.png','tall.png','small.png','missing.png')))
                with p.open() as f, patch('display.askopenfile',return_value=f), patch('display.messagebox.showerror') as error, patch('display.print_exception'):
                    c.importFile()
                self.assertEqual(len(c.displayElements),3)
                error.assert_called_once()
                for item in c.displayElements:
                    self.assertEqual(item.duration,7)
                    self.assertEqual(item.data.size,(12,8))
                    self.assertEqual(item.data.getpixel((5,3)),(255,0,0))
                self.assertEqual(c.displayElements[-1].data.getpixel((0,0)),(0,0,0))

    def test_unknown_record_is_skipped(self):
        c = self.controller()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'legacy.txt'
            p.write_text('unknown:x\nTXT:FF0000:000000:5:Hello\n')
            with p.open() as f, patch('display.askopenfile', return_value=f):
                c.importFile()
                self.assertTrue(f.closed)
        self.assertEqual(len(c.displayElements), 1)
        self.assertEqual(c.displayElements[0].data, 'Hello')

    def test_cancel_remembers_previous_directory(self):
        c = self.controller()
        c.lastImport = Mock(name='previous'); c.lastImport.name='/tmp/old.txt'
        with patch('display.askopenfile',return_value=None) as dialog:
            c.importFile()
        self.assertEqual(dialog.call_args.kwargs['initialfile'],'old.txt')
        self.assertEqual(dialog.call_args.kwargs['initialdir'],'/tmp')
        self.assertEqual(c.displayElements,[])
        c.setDisplayElement.assert_not_called()

    def test_malformed_text_closes_stream(self):
        c = self.controller()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'legacy.txt'
            p.write_text('TXT:invalid:000000:5:Hello\n')
            with p.open() as f, patch('display.askopenfile', return_value=f):
                with self.assertRaises(ValueError):
                    c.importFile()
                self.assertTrue(f.closed)
        self.assertEqual(c.displayElements, [])

    def test_parser_and_absolute_image_without_controller(self):
        import io
        import legacy_import
        self.assertEqual(list(legacy_import.records(io.StringIO('# comment\n\nunknown:x\n'))), [['unknown', 'x']])
        self.assertEqual(legacy_import.text_properties(['txt', 'FF0000', '0000000', '5']),
                         dict(duration=5, foregroundColor='#FF0000', backgroundColor='#000000'))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'image.png'
            Image.new('RGB', (12, 8), 'red').save(p)
            image = legacy_import.prepare_image(str(p), '/unused/legacy.txt', (12, 8), (12, 8))
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0))
