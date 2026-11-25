"""Playlist JSON formatting and atomic save behavior."""
import io
import os
import tempfile
from pathlib import Path
import json
import unittest
from playlist_json import write_playlist_json, save_playlist_atomic
from element import TestDisplayElement, TextDisplayElement


class PlaylistJsonWriterTests(unittest.TestCase):
    def serialize(self, elements):
        output = io.BytesIO()
        write_playlist_json(output, elements)
        return output.getvalue()

    def test_empty_playlist(self):
        self.assertEqual(self.serialize([]), b"[\n\n]\n")
        self.assertEqual(json.loads(self.serialize([])), [])

    def test_single_element_has_no_trailing_comma(self):
        data = self.serialize([TestDisplayElement(duration=7)])
        self.assertEqual(json.loads(data)[0]["duration"], 7)
        self.assertNotIn(b",\n]", data)

    def test_multiple_elements_keep_order_and_existing_separators(self):
        elements = [TestDisplayElement(duration=3), TestDisplayElement(duration=8)]
        data = self.serialize(elements)
        self.assertEqual([item["duration"] for item in json.loads(data)], [3, 8])
        self.assertIn(b"},\n", data)
        self.assertTrue(data.startswith(b"[\n"))
        self.assertTrue(data.endswith(b"\n]\n"))

    def test_unicode_and_special_text_round_trip(self):
        value = 'Snow \"falls\" \\ 雪\nline two'
        data = self.serialize([TextDisplayElement(data=value)])
        self.assertEqual(json.loads(data)[0]["text"], value)


class FakeElement:
    def __init__(self, content=b'{}', fail=False):
        self.content = content
        self.fail = fail

    def dumpJson(self, file):
        file.write(self.content)
        if self.fail:
            raise RuntimeError('serialization failed')


class AtomicSaveTests(unittest.TestCase):
    def test_creates_new_playlist(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'new.hol'
            save_playlist_atomic(path, [FakeElement()])
            self.assertEqual(path.read_bytes(), b'[\n{}\n]\n')

    def test_replaces_and_backs_up_previous_playlist(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'old.hol'
            path.write_bytes(b'previous')
            save_playlist_atomic(path, [FakeElement(b'{"a":1}')])
            self.assertEqual(path.read_bytes(), b'[\n{"a":1}\n]\n')
            self.assertEqual(Path(str(path) + '.bak').read_bytes(), b'previous')

    def test_failed_serialization_preserves_original_and_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'old.hol'
            path.write_bytes(b'previous')
            backup = Path(str(path) + '.bak')
            backup.write_bytes(b'older backup')
            with self.assertRaisesRegex(RuntimeError, 'serialization failed'):
                save_playlist_atomic(path, [FakeElement(fail=True)])
            self.assertEqual(path.read_bytes(), b'previous')
            self.assertEqual(backup.read_bytes(), b'older backup')
            self.assertEqual(sorted(p.name for p in Path(folder).iterdir()), ['old.hol', 'old.hol.bak'])

    def test_failed_new_save_leaves_no_partial_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'new.hol'
            with self.assertRaises(RuntimeError):
                save_playlist_atomic(path, [FakeElement(fail=True)])
            self.assertFalse(path.exists())
            self.assertEqual(os.listdir(folder), [])

    def test_failed_backup_copy_preserves_previous_backup(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'old.hol'
            path.write_bytes(b'previous')
            backup = Path(str(path) + '.bak')
            backup.write_bytes(b'older backup')
            def fail_copy(source, destination):
                Path(destination).write_bytes(b'partial')
                raise OSError('copy failed')
            with patch('shutil.copyfile', side_effect=fail_copy):
                with self.assertRaisesRegex(OSError, 'copy failed'):
                    save_playlist_atomic(path, [FakeElement()])
            self.assertEqual(path.read_bytes(), b'previous')
            self.assertEqual(backup.read_bytes(), b'older backup')
            self.assertEqual(sorted(os.listdir(folder)), ['old.hol', 'old.hol.bak'])
