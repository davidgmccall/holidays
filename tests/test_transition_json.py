"""Transition JSON escaping and schema regression coverage."""
import json
import unittest
from global_vars import Vars
from transition.transition import Transition
from transition.scroller import Scroller
from transition.spiral import Spiral


class TransitionJsonTests(unittest.TestCase):
    def test_base_name_with_quotes_backslash_unicode(self):
        name = 'Scroll "north"\\雪\nnext'
        obj = Transition(name=name, duration=0, steps=-3, useOther=True)
        data = json.loads(obj.dumpJson())
        self.assertEqual(data, {"name": name, "duration": 0, "direction": "in", "steps": -3, "useOther": True})

    def test_scroller_signed_offsets_and_out_direction(self):
        obj = Scroller(name='East "\\" ☃', direction=Vars.TRANSITION_OUT, steps=0, xstep=-2, ystep=0)
        data = json.loads(obj.dumpJson())
        self.assertEqual(data['name'], obj.name)
        self.assertEqual(data['direction'], 'out')
        self.assertEqual((data['steps'], data['xstep'], data['ystep']), (0, -2, 0))
        self.assertIs(data['useOther'], False)

    def test_spiral_preserves_spiral_direction(self):
        obj = Spiral(name='Spiral "🎄"', spiralDirection=Vars.TRANSITION_OUT, steps=5, useOther=True)
        data = json.loads(obj.dumpJson())
        self.assertEqual(data['name'], obj.name)
        self.assertEqual(data['spiralDirection'], 'out')
        self.assertEqual(data['direction'], 'in')
        self.assertIs(data['useOther'], True)

    def test_json_payloads_do_not_mutate_transition(self):
        obj = Transition(name='A\nB', steps=0)
        before = obj.__getstate__()
        self.assertEqual(json.loads(obj.dumpJson()), json.loads(obj.dumpJson()))
        self.assertEqual(obj.__getstate__(), before)
