"""Procedural seasonal sprites using the shared falling-particle lifecycle."""
import math
import random
from PIL import Image, ImageDraw
from global_vars import Vars
from transition.falling_particles import FallingParticles


class SeasonalParticles(FallingParticles):
    label = 'Seasonal Particles'
    drift = 0.25
    spin = 8

    def __init__(self, duration=5, steps=Vars.GRID_X_STEP_WIDTH * Vars.GRID_Y_STEP_HEIGHT // 2,
                 direction=Vars.TRANSITION_IN, useOther=False, name=None):
        super().__init__(duration, steps, direction, useOther, name or self.label)
        self._landedCache = {}

    def __setstate__(self, value):
        super().__setstate__(value)
        self._landedCache = {}

    def _makeParticle(self):
        # Visual animation only; not security-sensitive
        size = max(5, round(min(Vars.GRID_X_STEP_WIDTH, Vars.GRID_Y_STEP_HEIGHT) * random.uniform(1.15, 1.95)))  # nosec B311
        sprite = Image.new('RGBA', (300, 300))
        self._paint(ImageDraw.Draw(sprite))
        return sprite.resize((size, size), Image.Resampling.LANCZOS).rotate(
            # Visual animation only; not security-sensitive
            random.uniform(-35, 35), Image.Resampling.BICUBIC, expand=True)  # nosec B311

    def _landingSprite(self, sprite):
        return sprite if sprite is not None else self._makeParticle()

    def _drawParticle(self, image, sprite, x, y):
        rotated, offset = self._positionedSprite(sprite, x, y)
        super()._drawParticle(image, rotated, x + offset, y)

    def _positionedSprite(self, sprite, x, y):
        phase = y / max(1, Vars.GRID_Y_STEP_HEIGHT) + x * 0.13
        offset = round(math.sin(phase * 0.6) * Vars.GRID_X_STEP_WIDTH * self.drift)
        rotated = sprite.rotate(phase * self.spin, Image.Resampling.BICUBIC, expand=True)
        return rotated, offset

    def _drawLanded(self, image, draw, position, sprite):
        # Landed sprites never move; reuse their exact rotated pixels.
        x, y = position
        key = (sprite, Vars.GRID_X_STEP_WIDTH, Vars.GRID_Y_STEP_HEIGHT,
               self.drift, self.spin)
        cached = self._landedCache.get(position)
        if cached is None or cached[0][0] is not sprite or cached[0][1:] != key[1:]:
            cached = (key, self._positionedSprite(sprite, x, y))
            self._landedCache[position] = cached
        rotated, offset = cached[1]
        super()._drawParticle(image, rotated, x + offset, y)

    def reset(self, direction=Vars.FORWARDS, active=True):
        super().reset(direction, active)
        if self.atEnd:
            self._landedCache.clear()


class Hearts(SeasonalParticles):
    label = 'Hearts'

    def _paint(self, draw):
        # Visual animation only; not security-sensitive
        color = random.choice(('#ed2450', '#ff709e', '#bd153e', '#f94c72'))  # nosec B311
        points = []
        for i in range(181):
            t = i * math.tau / 180
            x = 16 * math.sin(t)**3
            y = 13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)
            points.append((150+7*x, 142-7*y))
        draw.polygon(points, fill=color, outline='#951438', width=4)
        draw.ellipse((76, 75, 107, 95), fill='#ffd4df')


class Shamrocks(SeasonalParticles):
    label = 'Shamrocks'

    def _paint(self, draw):
        # Visual animation only; not security-sensitive
        color = random.choice(('#168b38', '#36b64b', '#68c83e', '#087b42'))  # nosec B311
        draw.line([(150,155),(142,215),(116,265)], fill='#176b30', width=15)
        leaf = []
        for i in range(121):
            t = i * math.tau / 120
            x = 3.7 * 16 * math.sin(t)**3
            y = 3.7 * (13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)) + 55
            leaf.append((x, y))
        for angle in (-90, 30, 150):
            a = math.radians(angle)
            cos_a, sin_a = math.cos(a), math.sin(a)
            points = [(150+y*cos_a-x*sin_a,150+y*sin_a+x*cos_a) for x, y in leaf]
            draw.polygon(points, fill=color, outline='#125d2b', width=4)


class Petals(SeasonalParticles):
    label = 'Flower Petals'
    drift = 0.45
    spin = 16

    def _paint(self, draw):
        # Visual animation only; not security-sensitive
        color = random.choice(('#ffb6cf', '#f57cae', '#fff1ed', '#d997e8', '#ffcfde'))  # nosec B311
        points = []
        for i in range(121):
            t = i * math.tau / 120
            points.append((150+math.sin(t)*90*(0.85+0.25*math.cos(t)),150-120*math.cos(t)))
        draw.polygon(points, fill=color, outline='#ce789e', width=3)
        draw.line([(150,260),(137,190),(143,115)], fill='#e38fb0', width=5)


class Ornaments(SeasonalParticles):
    label = 'Christmas Ornaments'
    drift = 0.15
    spin = 4

    def _paint(self, draw):
        # Visual animation only; not security-sensitive
        color = random.choice(('#ce2338', '#167a45', '#e5ae28', '#3164c5', '#a344ac'))  # nosec B311
        draw.ellipse((132,12,168,49), outline='#d4af57', width=8)
        draw.rounded_rectangle((119,42,181,78), radius=5, fill='#d4af57')
        draw.ellipse((40,65,260,285), fill=color, outline='#a57b36', width=5)
        draw.arc((44,100,256,230), 10, 170, fill='#ffe6a0', width=12)
        draw.ellipse((83,105,120,155), fill='#fff1cf')
