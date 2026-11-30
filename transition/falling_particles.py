import random

from PIL import ImageDraw

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition


class FallingParticles(Transition):
    def __init__(
        self,
        duration=5,
        steps=Vars.GRID_X_STEP_WIDTH * Vars.GRID_Y_STEP_HEIGHT // 2,
        direction=Vars.TRANSITION_IN,
        useOther=False,
        name="Snow",
    ):
        Transition.__init__(
            self,
            duration=duration,
            steps=steps,
            direction=direction,
            useOther=useOther,
            name=name,
        )
        self._falling = {}
        self._fallen = {}
        self._flakes = {}

    def __setstate__(self, value):
        Transition.__setstate__(self, value)
        self._falling = {}
        self._fallen = {}
        self._flakes = {}

    def display(self, image, width, height, otherImage=None, background="#000000"):  # pylint: disable=too-many-locals
        if not self.atEnd and not Vars.EDITMODE and image is not None:
            self.reset(Vars.NO_DIRECTION, active=True)
            # add new particles
            xShuffled = [
                x * Vars.GRID_X_STEP_WIDTH
                for x in range(width // Vars.GRID_X_STEP_WIDTH)
            ]
            random.shuffle(xShuffled)
            for x in xShuffled:
                if (
                    not x in self._falling
                    and not (x, 0) in self._fallen
                    # Visual animation only; not security-sensitive
                    and random.randint(0, 100) >= 50  # nosec B311
                ):
                    self._falling[x] = -Vars.GRID_Y_STEP_HEIGHT
                    self._flakes[x] = self._makeParticle()
                    break

            # advance falling particles
            xKeys = list(self._falling.keys())
            for x in xKeys:
                y = self._falling[x]
                if (x, y + Vars.GRID_Y_STEP_HEIGHT) in self._fallen or y == (
                    height - Vars.GRID_Y_STEP_HEIGHT
                ):
                    self._fallen[(x, y)] = self._landingSprite(self._flakes.get(x))
                    del self._falling[x]
                    self._flakes.pop(x, None)
                else:
                    self._falling[x] = y + Vars.GRID_Y_STEP_HEIGHT

            # render particles
            retImage = image.copy()
            (w, h) = retImage.size
            draw = ImageDraw.Draw(retImage)
            for x, y in self._falling.items():
                if (x, y) < (w, h):
                    if x not in self._flakes:
                        self._flakes[x] = self._makeParticle()
                    flake = self._flakes[x]
                    self._drawParticle(retImage, flake, x, y)
            for t, sprite in self._fallen.items():
                if (t[0], t[1]) < (w, h):
                    self._drawLanded(retImage, draw, t, sprite)
            return retImage

        self.reset(Vars.NO_DIRECTION, active=False)
        return None

    def reset(self, direction=Vars.FORWARDS, active=True):
        Transition.reset(self, direction, active)
        if self.atEnd:
            self._falling = {}
            self._fallen = {}
            self._flakes = {}

    def _makeParticle(self):
        raise NotImplementedError

    def _landingSprite(self, sprite):
        return True

    def _drawParticle(self, image, sprite, x, y):
        image.paste(sprite, (x + (Vars.GRID_X_STEP_WIDTH - sprite.width) // 2,
                             y + (Vars.GRID_Y_STEP_HEIGHT - sprite.height) // 2), sprite)

    def _drawLanded(self, image, draw, position, sprite):
        radius = Vars.GRID_Y_STEP_HEIGHT // 4
        x, y = position
        draw.rounded_rectangle([(x-radius, y-radius),
            (x+Vars.GRID_X_STEP_WIDTH+radius, y+Vars.GRID_Y_STEP_HEIGHT+radius)],
            radius=radius, fill=colorTuple("#FFFFFF"), width=radius)
