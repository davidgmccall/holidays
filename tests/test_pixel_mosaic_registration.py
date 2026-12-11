"""Real registry, loader and demo playlist checks."""
import io
import json
from pathlib import Path
import unittest

from global_vars import Vars
from load_hol_json.load_hol_json import loadTransJson, load_hol_json
from transition import transIns, transOuts
from transition.pixel_mosaic import PIXEL_MOSAIC_NAMES, PixelMosaic


class PixelMosaicRegistrationTests(unittest.TestCase):
    def test_presets_and_json_roundtrip(self):
        for direction, presets in ((Vars.TRANSITION_IN, transIns), (Vars.TRANSITION_OUT, transOuts)):
            for name in PIXEL_MOSAIC_NAMES:
                matched = [x for x in presets if x.name == name]
                self.assertEqual(len(matched), 1)
                self.assertIsInstance(matched[0], PixelMosaic)
                self.assertEqual(matched[0].direction, direction)
                for use_other in (False, True):
                    original = PixelMosaic(name=name, direction=direction, duration=27, steps=19, useOther=use_other)
                    loaded = loadTransJson(json.loads(original.dumpJson()), direction)
                    self.assertIsInstance(loaded, PixelMosaic)
                    self.assertEqual(loaded.dumpJson(), original.dumpJson())

    def test_all_demo_playlists_and_real_loading(self):
        root = Path(__file__).resolve().parents[1] / 'config'
        for filename in ('all_transitions_demo.hol', 'all_transitions_with_next_demo.hol', 'pixel_mosaic_transitions_demo.hol'):
            entries = json.loads((root / filename).read_text())
            effect_entries = [entry for entry in entries if any((entry.get(key) or {}).get('name') in PIXEL_MOSAIC_NAMES for key in ('transIn', 'transOut'))]
            for key in ('transIn', 'transOut'):
                names = {(entry.get(key) or {}).get('name') for entry in effect_entries}
                self.assertTrue(set(PIXEL_MOSAIC_NAMES) <= names, (filename, key))
            loaded = load_hol_json(io.BytesIO(json.dumps(effect_entries).encode()))
            self.assertEqual(len(loaded), len(effect_entries))
            for source, element in zip(effect_entries, loaded):
                for key in ('transIn', 'transOut'):
                    original = source.get(key) or {}
                    if original.get('name') in PIXEL_MOSAIC_NAMES:
                        actual = getattr(element, key)
                        self.assertIsInstance(actual, PixelMosaic)
                        self.assertEqual(json.loads(actual.dumpJson()), original)
