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

    def __getstate__(self):
        return Transition.__getstate__(self)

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
                retImage = otherImage.copy().convert("RGBA")
                overlay = image.copy().convert("RGBA")
                rectColor = background + (0,)
            else:
                retImage = image.copy().convert("RGBA")
                overlay = Image.new("RGBA", image.size, background + (0,))
                rectColor = background + (255,)

            if retImage.size != (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT):
                retImage = retImage.resize(
                    (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                    Image.NEAREST,  # pylint: disable=no-member
                )

            if overlay.size != (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT):
                overlay = overlay.resize(
                    (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                    Image.NEAREST,  # pylint: disable=no-member
                )

            draw = ImageDraw.Draw(overlay)

            count = 0
            for p in self.__pixels:
                if count >= revel:
                    if self.direction == Vars.TRANSITION_IN:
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
                else:
                    if self.direction == Vars.TRANSITION_OUT:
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

                count += 1

            retImage = Image.alpha_composite(retImage, overlay)
            return retImage

        self.reset(Vars.NO_DIRECTION, active=False)
        return None

    def reset(self, direction=Vars.FORWARDS, active=True):
        Transition.reset(self, direction, active)
        if self.atEnd:
            self.__pixels = []
