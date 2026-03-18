import math

from PIL import Image, ImageDraw

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition


class Spiral(Transition):
    def __init__(
        self,
        duration=5,
        steps=Vars.GRID_X_STEP_WIDTH * Vars.GRID_Y_STEP_HEIGHT // 2,
        direction=Vars.TRANSITION_IN,
        spiralDirection=Vars.TRANSITION_IN,
        useOther=False,
        name="Spiral",
    ):
        Transition.__init__(
            self,
            duration=duration,
            steps=steps,
            direction=direction,
            useOther=useOther,
            name=name,
        )
        self.__spiralDirection = spiralDirection

    def __getstate__(self):
        return Transition.__getstate__(self) + (self.__spiralDirection,)

    def __setstate__(self, value):
        if len(value) == 9:
            Transition.__setstate__(self, value[0:8])
            self.__spiralDirection = value[8]
        else:
            Transition.__setstate__(self, value[0:7])
            self.__spiralDirection = value[7]

    def dumpJson(self):
        return f"""{{
      "name": "{self.name}",
      "duration": {self.duration},
      "direction": "{"in" if self.direction == Vars.TRANSITION_IN else "out"}",
      "spiralDirection": "{"in" if self.__spiralDirection == Vars.TRANSITION_IN else "out"}",
      "steps": {self.steps},
      "useOther": {"true" if self.useOther else "false"}
    }}"""

    def display(self, image, width, height, otherImage=None, background="#000000"):
        if not self.atEnd and not Vars.EDITMODE and image is not None:
            self.reset(Vars.NO_DIRECTION, active=True)
            background = colorTuple(background)

            if self.useOther and otherImage is not None:
                if self.direction == Vars.TRANSITION_IN:
                    overlay = otherImage.copy().convert("RGBA")
                    retImage = image.copy().convert("RGBA")
                    rectColor = background + (0,)
                else:
                    retImage = otherImage.copy().convert("RGBA")
                    overlay = image.copy().convert("RGBA")
                    rectColor = background + (0,)
            else:
                if self.direction == Vars.TRANSITION_IN:
                    retImage = image.copy().convert("RGBA")
                    overlay = Image.new("RGBA", image.size, background + (255,))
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

            if self.__spiralDirection == Vars.TRANSITION_IN:
                self.spiralIn(draw, width, height, rectColor)
            else:
                self.spiralOut(draw, width, height, rectColor)

            retImage = Image.alpha_composite(retImage, overlay)
            return retImage

        self.reset(Vars.NO_DIRECTION, active=False)
        return None

    def spiralIn(self, draw, width, height, background):  # pylint: disable=too-many-locals
        xDir = Vars.GRID_X_STEP_WIDTH
        xStart = 0
        xEnd = width
        xCur = 0
        yDir = Vars.GRID_Y_STEP_HEIGHT
        yStart = Vars.GRID_Y_STEP_HEIGHT
        yEnd = height
        yCur = 0
        cnt = 0
        totalRects = width * height / Vars.GRID_X_STEP_WIDTH / Vars.GRID_Y_STEP_HEIGHT
        revel = int(
            1.0
            * self.step
            / self.steps
            * width
            * height
            / Vars.GRID_X_STEP_WIDTH
            / Vars.GRID_Y_STEP_HEIGHT
        )
        loop = 0
        while cnt < totalRects and loop < 10:
            loop += 1
            if xStart != xEnd and cnt < totalRects:
                for x in range(xStart, xEnd, xDir):
                    loop = 0
                    cnt += 1
                    if cnt <= revel:
                        draw.rectangle(
                            [
                                (x, yCur),
                                (
                                    x + Vars.GRID_X_STEP_WIDTH,
                                    yCur + Vars.GRID_Y_STEP_HEIGHT,
                                ),
                            ],
                            outline=background,
                            fill=background,
                        )

                xDir *= -1
                (xEnd, xStart) = (xStart, xEnd)
                if xDir < 0:
                    xEnd -= Vars.GRID_X_STEP_WIDTH
                    xStart -= 2 * Vars.GRID_X_STEP_WIDTH
                    xCur = xStart + Vars.GRID_X_STEP_WIDTH
                else:
                    xEnd += Vars.GRID_X_STEP_WIDTH
                    xStart += 2 * Vars.GRID_X_STEP_WIDTH
                    xCur = xStart - Vars.GRID_X_STEP_WIDTH

            if yStart != yEnd and cnt < totalRects:
                for y in range(yStart, yEnd, yDir):
                    loop = 0
                    cnt += 1
                    if cnt <= revel:
                        draw.rectangle(
                            [
                                (xCur, y),
                                (
                                    xCur + Vars.GRID_X_STEP_WIDTH,
                                    y + Vars.GRID_Y_STEP_HEIGHT,
                                ),
                            ],
                            outline=background,
                            fill=background,
                        )

                yDir *= -1
                (yEnd, yStart) = (yStart, yEnd)
                if yDir < 0:
                    yEnd -= Vars.GRID_Y_STEP_HEIGHT
                    yStart -= 2 * Vars.GRID_Y_STEP_HEIGHT
                    yCur = yStart + Vars.GRID_Y_STEP_HEIGHT
                else:
                    yEnd += Vars.GRID_Y_STEP_HEIGHT
                    yStart += 2 * Vars.GRID_Y_STEP_HEIGHT
                    yCur = yStart - Vars.GRID_Y_STEP_HEIGHT

    def spiralOut(self, draw, width, height, background):  # pylint: disable=too-many-locals
        xDir = Vars.GRID_X_STEP_WIDTH
        minHalf = int(math.ceil(min(width, height) / 2.0))
        xStart = minHalf
        xEnd = xStart + Vars.GRID_X_STEP_WIDTH
        xCur = xStart
        yDir = Vars.GRID_Y_STEP_HEIGHT
        yStart = minHalf - Vars.GRID_Y_STEP_HEIGHT
        yEnd = height - minHalf + Vars.GRID_Y_STEP_HEIGHT
        yCur = yStart
        cnt = 0
        firstYChange = -Vars.GRID_Y_STEP_HEIGHT
        firstXChange = -Vars.GRID_X_STEP_WIDTH
        totalRects = width * height / Vars.GRID_X_STEP_WIDTH / Vars.GRID_Y_STEP_HEIGHT
        revel = int(
            1.0
            * self.step
            / self.steps
            * width
            * height
            / Vars.GRID_X_STEP_WIDTH
            / Vars.GRID_Y_STEP_HEIGHT
        )
        while cnt < revel:
            if (
                xStart >= -Vars.GRID_Y_STEP_HEIGHT
                and xEnd <= width
                and cnt < totalRects
            ):
                for x in range(xStart, xEnd, xDir):
                    cnt += 1

                    if cnt <= revel:
                        draw.rectangle(
                            [
                                (x, yCur),
                                (
                                    x + Vars.GRID_X_STEP_WIDTH,
                                    yCur + Vars.GRID_Y_STEP_HEIGHT,
                                ),
                            ],
                            outline=background,
                            fill=background,
                        )

                xDir *= -1
                (xEnd, xStart) = (xStart, xEnd)
                if xDir < 0:
                    xEnd -= 3 * Vars.GRID_X_STEP_WIDTH + firstXChange
                    xStart -= 2 * Vars.GRID_X_STEP_WIDTH
                    xCur = xStart + Vars.GRID_X_STEP_WIDTH
                else:
                    xEnd += 3 * Vars.GRID_X_STEP_WIDTH
                    xStart += 2 * Vars.GRID_X_STEP_WIDTH
                    xCur = xStart - Vars.GRID_X_STEP_WIDTH
                firstXChange = 0

            if -Vars.GRID_X_STEP_WIDTH <= yStart <= height and cnt < totalRects:
                for y in range(yStart, yEnd, yDir):
                    cnt += 1
                    if cnt <= revel:
                        draw.rectangle(
                            [
                                (xCur, y),
                                (
                                    xCur + Vars.GRID_X_STEP_WIDTH,
                                    y + Vars.GRID_Y_STEP_HEIGHT,
                                ),
                            ],
                            outline=background,
                            fill=background,
                        )

                yDir *= -1
                (yEnd, yStart) = (yStart, yEnd)
                if yDir < 0:
                    yEnd -= 3 * Vars.GRID_Y_STEP_HEIGHT + firstYChange
                    yStart -= 2 * Vars.GRID_Y_STEP_HEIGHT
                    yCur = yStart + Vars.GRID_Y_STEP_HEIGHT
                else:
                    yEnd += 3 * Vars.GRID_Y_STEP_HEIGHT
                    yStart += 2 * Vars.GRID_Y_STEP_HEIGHT
                    yCur = yStart - Vars.GRID_Y_STEP_HEIGHT
                firstYChange = 0

    def reset(self, direction=Vars.FORWARDS, active=True):
        Transition.reset(self, direction, active)
