import json
import unittest
from unittest.mock import patch
from PIL import Image
from global_vars import Vars
from transition import AutumnLeaves, transIns, transOuts
from load_hol_json.load_hol_json import loadTransJson


class AutumnLeafTests(unittest.TestCase):
    def test_sprite_and_playback(self):
        effect = AutumnLeaves(steps=8)
        image = Image.new('RGB', (160,160))
        with patch.object(Vars, 'EDITMODE', False), patch('transition.falling_particles.random.shuffle'), patch('transition.falling_particles.random.randint', return_value=100):
            frame = effect.display(image,160,160)
            self.assertIsNotNone(frame.getbbox())
            sprite = effect._flakes[0]
            self.assertEqual(sprite.getchannel('A').getextrema()[0],0)
            effect.display(image,160,160)
            self.assertIs(effect._flakes[0],sprite)
            for _ in range(3):
                effect.display(image,160,160)
            self.assertIs(effect._fallen[(0,120)],sprite)
            self.assertIsNone(image.getbbox())
            for _ in range(8):
                effect.stepAnimationForward()
            self.assertIsNone(effect.display(image,160,160))
            self.assertFalse(effect._fallen)

    def test_menu_and_serialization(self):
        for menu, direction in ((transIns,Vars.TRANSITION_IN),(transOuts,Vars.TRANSITION_OUT)):
            effect = next(t for t in menu if isinstance(t,AutumnLeaves))
            restored = loadTransJson(json.loads(effect.dumpJson()),direction)
            self.assertIsInstance(restored,AutumnLeaves)
            self.assertEqual(restored.direction,direction)
            self.assertEqual(restored.steps,effect.steps)
