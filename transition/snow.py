import random

from PIL import ImageDraw

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition


class Snow(Transition):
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
        self.__falling = {}
        self.__fallen = {}

    def __getstate__(self):
        return Transition.__getstate__(self)

    def __setstate__(self, value):
        Transition.__setstate__(self, value)
        self.__falling = {}
        self.__fallen = {}

    def setUseOther(self, useOther):
        """ignore"""

    def display(self, image, width, height, otherImage=None, background="#000000"):  # pylint: disable=too-many-locals
        if not self.atEnd and not Vars.EDITMODE and image is not None:
            self.reset(Vars.NO_DIRECTION, active=True)
            # add new snow
            xShuffled = [
                x * Vars.GRID_X_STEP_WIDTH
                for x in list(range(width // Vars.GRID_X_STEP_WIDTH))
            ]
            random.shuffle(xShuffled)
            for x in xShuffled:
                if (
                    not x in self.__falling
                    and not (x, 0) in self.__fallen
                    and random.randint(0, 100) >= 50
                ):
                    self.__falling[x] = -Vars.GRID_Y_STEP_HEIGHT
                    break

            # increment all falling snow
            xKeys = list(self.__falling.keys())
            for x in xKeys:
                y = self.__falling[x]
                if (x, y + Vars.GRID_Y_STEP_HEIGHT) in self.__fallen or y == (
                    height - Vars.GRID_Y_STEP_HEIGHT
                ):
                    self.__fallen[(x, y)] = True
                    del self.__falling[x]
                else:
                    self.__falling[x] = y + Vars.GRID_Y_STEP_HEIGHT

            # add snow to image
            retImage = image.copy()
            (w, h) = retImage.size
            draw = ImageDraw.Draw(retImage)
            for x, y in self.__falling.items():
                if (x, y) < (w, h):
                    draw.line(
                        [
                            (x, y),
                            (
                                x + Vars.GRID_X_STEP_WIDTH,
                                y + Vars.GRID_Y_STEP_HEIGHT,
                            ),
                        ],
                        colorTuple("#FFFFFF"),
                        width=4,
                    )
                    draw.line(
                        [
                            (x, y + Vars.GRID_Y_STEP_HEIGHT),
                            (x + Vars.GRID_X_STEP_WIDTH, y),
                        ],
                        colorTuple("#FFFFFF"),
                        width=4,
                    )
                    draw.line(
                        [
                            (x, y + Vars.GRID_Y_STEP_HEIGHT // 2),
                            (
                                x + Vars.GRID_X_STEP_WIDTH,
                                y + Vars.GRID_Y_STEP_HEIGHT // 2,
                            ),
                        ],
                        colorTuple("#FFFFFF"),
                        width=4,
                    )
                    draw.line(
                        [
                            (x + Vars.GRID_X_STEP_WIDTH // 2, y),
                            (
                                x + Vars.GRID_X_STEP_WIDTH // 2,
                                y + Vars.GRID_Y_STEP_HEIGHT,
                            ),
                        ],
                        colorTuple("#FFFFFF"),
                        width=4,
                    )
            for t in self.__fallen:
                if (t[0], t[1]) < (w, h):
                    radius = Vars.GRID_Y_STEP_HEIGHT // 4
                    draw.rounded_rectangle(
                        [
                            (t[0] - radius, t[1] - radius),
                            (
                                t[0] + Vars.GRID_X_STEP_WIDTH + radius,
                                t[1] + Vars.GRID_Y_STEP_HEIGHT + radius,
                            ),
                        ],
                        radius=radius,
                        fill=colorTuple("#FFFFFF"),
                        width=radius,
                    )
            return retImage

        self.reset(Vars.NO_DIRECTION, active=False)
        return None

    def reset(self, direction=Vars.FORWARDS, active=True):
        Transition.reset(self, direction, active)
        if self.atEnd:
            self.__falling = {}
            self.__fallen = {}
