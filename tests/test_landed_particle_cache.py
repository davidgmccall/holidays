import copy
import random
import unittest
from unittest.mock import patch
from PIL import Image, ImageChops
from global_vars import Vars
from transition.seasonal_particles import SeasonalParticles, Hearts, Shamrocks, Petals, Ornaments


class LandedParticleCacheTests(unittest.TestCase):
    def test_cached_frames_match_original(self):
        for cls in (Hearts, Shamrocks, Petals, Ornaments):
            with self.subTest(cls=cls), patch.object(Vars, 'EDITMODE', False):
                original = cls(steps=100)
                cached = cls(steps=100)
                image = Image.new('RGB', (160, 160), '#345678')
                random.seed(73)
                with patch.object(SeasonalParticles, '_drawLanded', lambda self, im, draw, pos, sprite: self._drawParticle(im, sprite, *pos)):
                    expected = [original.display(image, 160, 160) for _ in range(25)]
                random.seed(73)
                for frame in expected:
                    actual = cached.display(image, 160, 160)
                    self.assertIsNone(ImageChops.difference(frame, actual).getbbox())
                self.assertTrue(cached._landedCache)
                self.assertFalse(copy.deepcopy(cached)._landedCache)
                cached.reset(Vars.BACKWARDS, active=False)
                self.assertFalse(cached._landedCache)

    def test_reuse_and_invalidate(self):
        effect = Hearts()
        sprite = Image.new('RGBA', (30, 30), 'red')
        image = Image.new('RGB', (160, 160))
        with patch.object(effect, '_positionedSprite', wraps=effect._positionedSprite) as render:
            effect._drawLanded(image, None, (40, 40), sprite)
            effect._drawLanded(image, None, (40, 40), sprite)
            self.assertEqual(render.call_count, 1)
            effect._drawLanded(image, None, (40, 40), sprite.copy())
            self.assertEqual(render.call_count, 2)
            with patch.object(Vars, 'GRID_X_STEP_WIDTH', 42):
                effect._drawLanded(image, None, (40, 40), sprite)
                effect._drawLanded(image, None, (40, 40), sprite)
            self.assertEqual(render.call_count, 3)
            effect._drawLanded(image, None, (40, 40), sprite)
            self.assertEqual(render.call_count, 4)
