import random
import unittest
from unittest.mock import patch
from PIL import Image
from global_vars import Vars
from transition.snow import Snow


class SnowflakeTests(unittest.TestCase):
    def test_random_crystals_have_transparent_backgrounds(self):
        with patch('transition.snow.random.uniform', wraps=random.uniform):
            flakes = [Snow._makeFlake() for _ in range(12)]
        self.assertGreater(len({(f.size, f.tobytes()) for f in flakes}), 1)
        for flake in flakes:
            self.assertEqual(flake.mode, 'RGBA')
            low, high = flake.getchannel('A').getextrema()
            self.assertEqual(low, 0)
            self.assertGreater(high, 128)

    def test_larger_flake_size_range(self):
        with patch.object(Vars, 'GRID_X_STEP_WIDTH', 40), patch.object(Vars, 'GRID_Y_STEP_HEIGHT', 40):
            for fraction, expected in ((0, 46), (1, 78)):
                with patch('transition.snow.random.uniform', side_effect=lambda a, b: a + (b-a)*fraction):
                    self.assertEqual(Snow._makeFlake().size, (expected, expected))

    def test_flake_retains_appearance_until_landing(self):
        effect = Snow(steps=8)
        image = Image.new('RGB', (160, 160))
        with patch.object(Vars, 'EDITMODE', False), patch('transition.snow.random.shuffle'), patch('transition.snow.random.randint', return_value=100):
            frame = effect.display(image, 160, 160)
            sprite = effect._Snow__flakes[0]
            self.assertIsNotNone(frame.getbbox())
            self.assertIsNone(image.getbbox())
            effect.display(image, 160, 160)
            self.assertIs(effect._Snow__flakes[0], sprite)
            for _ in range(3):
                effect.display(image, 160, 160)
            self.assertNotIn(0, effect._Snow__flakes)
            self.assertIn((0, 120), effect._Snow__fallen)
