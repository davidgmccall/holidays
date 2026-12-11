"""Verify menu registration and .hol transition loading."""
import json
import unittest

from global_vars import Vars
from load_hol_json.load_hol_json import loadTransJson, _load_element_transition
from transition import Reveal, REVEAL_NAMES, transIns, transOuts


class RevealRegistrationTests(unittest.TestCase):
    def test_menu_presets_and_playlist_roundtrip(self):
        for presets, direction in ((transIns, Vars.TRANSITION_IN),
                                   (transOuts, Vars.TRANSITION_OUT)):
            # Select by stable names, not their position among other transition families.
            reveals = [item for item in presets if item.name in REVEAL_NAMES]
            self.assertEqual([item.name for item in reveals], list(REVEAL_NAMES))
            for preset in reveals:
                self.assertIsInstance(preset, Reveal)
                self.assertEqual(preset.direction, direction)
                payload = json.loads(preset.dumpJson())
                payload.update(duration=31, steps=12, useOther=True)
                restored = loadTransJson(payload, direction)
                self.assertIsInstance(restored, Reveal)
                self.assertEqual(json.loads(restored.dumpJson()), payload)
                from_element = _load_element_transition({"trans": payload}, "trans", direction, 0)
                self.assertIsInstance(from_element, Reveal)
                self.assertEqual(json.loads(from_element.dumpJson()), payload)

    def test_both_demo_playlists_include_all_reveals(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1] / 'config'
        for filename, neighbor in (('all_transitions_demo.hol', False),
                                   ('all_transitions_with_next_demo.hol', True)):
            entries = json.loads((root / filename).read_text())
            for name in REVEAL_NAMES:
                matches = [i for i, item in enumerate(entries)
                           if item.get('source') == 'Transition demo 17a/17b: ' + name]
                self.assertEqual(len(matches), 1)
                index = matches[0]
                for field, direction in (('transIn', Vars.TRANSITION_IN),
                                         ('transOut', Vars.TRANSITION_OUT)):
                    payload = entries[index][field]
                    self.assertEqual(payload['name'], name)
                    self.assertIs(payload['useOther'], neighbor)
                    restored = _load_element_transition(entries[index], field, direction, index)
                    self.assertIsInstance(restored, Reveal)
                    self.assertEqual(restored.direction, direction)
                if neighbor:
                    self.assertIsNone(entries[index - 1]['transOut'])
                    self.assertIsNone(entries[index + 1]['transIn'])
