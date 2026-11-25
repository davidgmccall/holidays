from itertools import islice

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
        base_length = 8 if len(value) == 9 else 7
        super().__setstate__(value[:base_length])
        self.__spiralDirection = value[base_length]

    def _jsonPayload(self):
        payload = super()._jsonPayload()
        payload["spiralDirection"] = (
            "in" if self.__spiralDirection == Vars.TRANSITION_IN else "out"
        )
        return payload

    def display(self, image, width, height, otherImage=None, background="#000000"):
        if not self.atEnd and not Vars.EDITMODE and image is not None:
            self.reset(Vars.NO_DIRECTION, active=True)
            background = colorTuple(background)

            if self.useOther and otherImage is not None:
                if self.direction == Vars.TRANSITION_IN:
                    overlay = self._prepareRGBAImage(otherImage)
                    retImage = self._prepareRGBAImage(image)
                else:
                    retImage = self._prepareRGBAImage(otherImage)
                    overlay = self._prepareRGBAImage(image)
                rectColor = background + (0,)
            else:
                retImage = self._prepareRGBAImage(image)
                alpha = 255 if self.direction == Vars.TRANSITION_IN else 0
                overlay = self._fitDisplayImage(
                    Image.new("RGBA", image.size, background + (alpha,))
                )
                rectColor = background + (255 - alpha,)

            draw = ImageDraw.Draw(overlay)

            if self.__spiralDirection == Vars.TRANSITION_IN:
                self.spiralIn(draw, width, height, rectColor)
            else:
                self.spiralOut(draw, width, height, rectColor)

            retImage = Image.alpha_composite(retImage, overlay)
            return retImage

        self.reset(Vars.NO_DIRECTION, active=False)
        return None

    @staticmethod
    def _gridCoordinates(columns, rows):
        """Visit each cell once, clockwise from the upper-left corner."""
        left, top = 0, 0
        right, bottom = columns - 1, rows - 1
        while left <= right and top <= bottom:
            for x in range(left, right + 1):
                yield x, top
            top += 1
            for y in range(top, bottom + 1):
                yield right, y
            right -= 1
            if top <= bottom:
                for x in range(right, left - 1, -1):
                    yield x, bottom
                bottom -= 1
            if left <= right:
                for y in range(bottom, top - 1, -1):
                    yield left, y
                left += 1

    def _drawSpiral(self, draw, width, height, background, outward):
        if self.atEnd:
            draw.rectangle([(0, 0), (width - 1, height - 1)], outline=background, fill=background)
            return
        dx, dy = Vars.GRID_X_STEP_WIDTH, Vars.GRID_Y_STEP_HEIGHT
        columns = (width + dx - 1) // dx
        rows = (height + dy - 1) // dy
        reveal = max(0, self.step * columns * rows // self.steps)
        coordinates = self._gridCoordinates(columns, rows)
        if outward:
            coordinates = reversed(list(coordinates))
        for x, y in islice(coordinates, reveal):
            draw.rectangle(
                [(x * dx, y * dy), (min(width, (x + 1) * dx) - 1,
                                     min(height, (y + 1) * dy) - 1)],
                outline=background, fill=background,
            )

    def spiralIn(self, draw, width, height, background):
        self._drawSpiral(draw, width, height, background, outward=False)

    def spiralOut(self, draw, width, height, background):
        self._drawSpiral(draw, width, height, background, outward=True)
