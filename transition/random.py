import random

from PIL import Image, ImageDraw

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition


class Random(Transition):
    def __init__(
        self,
        duration=5,
        steps=Vars.GRID_X_STEP_WIDTH * Vars.GRID_Y_STEP_HEIGHT // 2,
        direction=Vars.TRANSITION_IN,
        useOther=False,
        name="Random",
    ):
        Transition.__init__(
            self,
            duration=duration,
            steps=steps,
            direction=direction,
            useOther=useOther,
            name=name,
        )
        self.__pixels = []

    def __setstate__(self, value):
        Transition.__setstate__(self, value)
        self.__pixels = []

    def display(self, image, width, height, otherImage=None, background="#000000"):
        if not self.atEnd and not Vars.EDITMODE and image is not None:
            self.reset(Vars.NO_DIRECTION, active=True)
            background = colorTuple(background)

            if len(self.__pixels) == 0:
                # random x and y
                for x in range(width // Vars.GRID_X_STEP_WIDTH):
                    for y in range(height // Vars.GRID_Y_STEP_HEIGHT):
                        self.__pixels.append(
                            (x * Vars.GRID_X_STEP_WIDTH, y * Vars.GRID_Y_STEP_HEIGHT)
                        )
                random.shuffle(self.__pixels)

            revel = len(self.__pixels) * self.step // self.steps

            if self.useOther and otherImage is not None:
                retImage = self._prepareRGBAImage(otherImage)
                overlay = self._prepareRGBAImage(image)
                rectColor = background + (0,)
            else:
                retImage = self._prepareRGBAImage(image)
                overlay = self._fitDisplayImage(
                    Image.new("RGBA", image.size, background + (0,))
                )
                rectColor = background + (255,)

            draw = ImageDraw.Draw(overlay)

            boundary = max(0, revel)
            if self.direction == Vars.TRANSITION_IN:
                pixels = self.__pixels[boundary:]
            elif self.direction == Vars.TRANSITION_OUT:
                pixels = self.__pixels[:boundary]
            else:
                pixels = ()

            for p in pixels:
                draw.rectangle(
                    [
                        p,
                        (
                            p[0] + Vars.GRID_X_STEP_WIDTH,
                            p[1] + Vars.GRID_Y_STEP_HEIGHT,
                        ),
                    ],
                    outline=rectColor,
                    fill=rectColor,
                )

            retImage = Image.alpha_composite(retImage, overlay)
            return retImage

        self.reset(Vars.NO_DIRECTION, active=False)
        return None

    def reset(self, direction=Vars.FORWARDS, active=True):
        Transition.reset(self, direction, active)
        if self.atEnd:
            self.__pixels = []
