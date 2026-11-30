import math
import random
from PIL import Image, ImageDraw
from global_vars import Vars
from transition.falling_particles import FallingParticles


class AutumnLeaves(FallingParticles):
    def __init__(self, duration=5, steps=Vars.GRID_X_STEP_WIDTH * Vars.GRID_Y_STEP_HEIGHT // 2,
                 direction=Vars.TRANSITION_IN, useOther=False, name='Autumn Leaves'):
        super().__init__(duration, steps, direction, useOther, name)

    def _makeParticle(self):
        # Visual animation only; not security-sensitive
        size = max(5, round(min(Vars.GRID_X_STEP_WIDTH, Vars.GRID_Y_STEP_HEIGHT) * random.uniform(1.15, 1.95)))  # nosec B311
        side = size * 3
        sprite = Image.new('RGBA', (side, side))
        draw = ImageDraw.Draw(sprite)
        # Visual animation only; not security-sensitive
        color = random.choice(('#d94b24', '#e88919', '#efbd35', '#a83726', '#98602c'))  # nosec B311
        maple = [(50,8),(59,29),(73,17),(72,38),(91,32),(83,54),(94,60),(59,75),(50,88),(41,75),(6,60),(17,54),(9,32),(28,38),(27,17),(41,29)]
        oak = [(50,7),(62,14),(65,26),(79,23),(85,34),(72,43),(89,49),(83,61),(66,65),(71,75),(50,87),(29,75),(34,65),(17,61),(11,49),(28,43),(15,34),(21,23),(35,26),(38,14)]
        def points(coords):
            return [(round(x*side/100), round(y*side/100)) for x,y in coords]
        # Visual animation only; not security-sensitive
        draw.polygon(points(random.choice((maple, oak))), fill=color, outline='#71391e', width=max(1, side//65))  # nosec B311
        draw.line(points([(50,18),(50,96)]), fill='#71391e', width=max(1,side//40))
        for y in (38,54,69):
            for sign in (-1,1):
                draw.line(points([(50,y+9),(50+sign*23,y-5)]), fill='#71391e', width=max(1,side//65))
        # Visual animation only; not security-sensitive
        return sprite.resize((size,size), Image.Resampling.LANCZOS).rotate(random.randrange(360), Image.Resampling.BICUBIC, expand=True)  # nosec B311

    def _landingSprite(self, sprite):
        return sprite if sprite is not None else self._makeParticle()

    def _drawParticle(self, image, sprite, x, y):
        phase = y / max(1, Vars.GRID_Y_STEP_HEIGHT) + x * 0.13
        drift = round(math.sin(phase * 0.6) * Vars.GRID_X_STEP_WIDTH * 0.35)
        rotated = sprite.rotate(phase * 12, Image.Resampling.BICUBIC, expand=True)
        super()._drawParticle(image, rotated, x + drift, y)

    def _drawLanded(self, image, draw, position, sprite):
        super()._drawParticle(image, sprite, *position)
