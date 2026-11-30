import math
import random
from PIL import Image, ImageDraw
from global_vars import Vars
from transition.falling_particles import FallingParticles


class Snow(FallingParticles):
    # Compatibility aliases for existing diagnostic tests.
    _Snow__falling = property(lambda self: self._falling)
    _Snow__fallen = property(lambda self: self._fallen)
    _Snow__flakes = property(lambda self: self._flakes)

    def _makeParticle(self):
        return self._makeFlake()

    @staticmethod
    def _makeFlake():
        """Create a transparent, randomly shaped six-arm snow crystal."""
        cell = min(Vars.GRID_X_STEP_WIDTH, Vars.GRID_Y_STEP_HEIGHT)
        # Visual animation only; not security-sensitive
        size = max(3, round(cell * random.uniform(1.15, 1.95)))  # nosec B311
        scale = 3
        side = size * scale
        sprite = Image.new("RGBA", (side, side))
        draw = ImageDraw.Draw(sprite)
        center = (side - 1) / 2
        radius = center * 0.88
        # Visual animation only; not security-sensitive
        angle = random.uniform(0, math.pi / 3)  # nosec B311
        # Visual animation only; not security-sensitive
        branches = random.choice((1, 2, 3))  # nosec B311
        # Visual animation only; not security-sensitive
        thickness = max(1, round(side * random.uniform(0.035, 0.065)))  # nosec B311
        def point(a, r, origin=(center, center)):
            return (origin[0] + math.cos(a) * r, origin[1] + math.sin(a) * r)
        branch_radii = [radius * (0.45 + 0.4 * branch / max(1, branches - 1))
                        for branch in range(branches)]
        for arm in range(6):
            a = angle + arm * math.pi / 3
            draw.line([(center, center), point(a, radius)], fill="white", width=thickness)
            for r in branch_radii:
                start = point(a, r)
                for sign in (-1, 1):
                    end = point(a + sign * math.pi / 3, radius * 0.28, start)
                    draw.line([start, end], fill="white", width=thickness)
        return sprite.resize((size, size), Image.Resampling.LANCZOS)

