import unittest
from unittest.mock import patch
import json
from PIL import Image
from global_vars import Vars
from transition import Hearts, Shamrocks, Petals, Ornaments, transIns, transOuts
from load_hol_json.load_hol_json import loadTransJson, _KNOWN_TRANSITION_NAMES


class SeasonalTests(unittest.TestCase):
    def test_render_and_complete(self):
        for cls in (Hearts, Shamrocks, Petals, Ornaments):
            with self.subTest(cls=cls), patch.object(Vars, 'EDITMODE', False), patch('transition.falling_particles.random.shuffle'), patch('transition.falling_particles.random.randint', return_value=100):
                effect = cls(steps=8)
                image = Image.new('RGB', (160,160))
                self.assertIsNotNone(effect.display(image,160,160).getbbox())
                sprite = effect._flakes[0]
                self.assertEqual(sprite.getchannel('A').getextrema(), (0,255))
                for _ in range(4):
                    effect.display(image,160,160)
                self.assertIs(effect._fallen[(0,120)],sprite)
                self.assertIsNone(image.getbbox())
                for _ in range(8):
                    effect.stepAnimationForward()
                self.assertIsNone(effect.display(image,160,160))
                self.assertFalse(effect._fallen)

    def test_registration_and_roundtrip(self):
        for cls in (Hearts, Shamrocks, Petals, Ornaments):
            for menu, direction in ((transIns,Vars.TRANSITION_IN),(transOuts,Vars.TRANSITION_OUT)):
                with self.subTest(cls=cls,direction=direction):
                    effect = next(t for t in menu if isinstance(t,cls))
                    self.assertIn(effect.name,_KNOWN_TRANSITION_NAMES)
                    restored = loadTransJson(json.loads(effect.dumpJson()),direction)
                    self.assertIsInstance(restored,cls)
                    self.assertEqual(restored.direction,direction)
                    self.assertEqual(restored.steps,effect.steps)

    def test_particles_outside_resized_image_are_not_drawn(self):
        effect = Hearts(steps=8)
        image = Image.new('RGB', (80, 80))
        x = 3 * Vars.GRID_X_STEP_WIDTH
        effect._falling[x] = 0
        effect._fallen[(x, 0)] = True
        with patch.object(Vars, 'EDITMODE', False), patch('transition.falling_particles.random.randint', return_value=0), patch.object(effect, '_drawParticle') as falling, patch.object(effect, '_drawLanded') as landed:
            result = effect.display(image, 160, 160)
        falling.assert_not_called()
        landed.assert_not_called()
        self.assertIsNone(result.getbbox())
        self.assertEqual(effect._falling[x], Vars.GRID_Y_STEP_HEIGHT)
