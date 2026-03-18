from PIL import Image, ImageDraw

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition


class Zoomer(Transition):
    def __init__(
        self,
        duration=20,
        steps=Vars.GRID_X_STEP_WIDTH,
        direction=Vars.TRANSITION_IN,
        useOther=False,
        name="Zoomer",
    ):
        Transition.__init__(
            self,
            duration=duration,
            steps=steps,
            direction=direction,
            useOther=useOther,
            name=name,
        )

    def __getstate__(self):
        return Transition.__getstate__(self)

    def __setstate__(self, value):
        Transition.__setstate__(self, value)

    def display(self, image, width, height, otherImage=None, background="#000000"):
        if not self.atEnd and not Vars.EDITMODE and image is not None:
            background = colorTuple(background)
            self.reset(Vars.NO_DIRECTION, active=True)

            curStep = self.steps - self.step
            if self.direction == Vars.TRANSITION_IN:
                curStep = self.step

            if self.useOther and otherImage is not None:
                blank = otherImage.copy()
                if blank.size != (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT):
                    blank = blank.resize(
                        (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                        Image.NEAREST,  # pylint: disable=no-member
                    )
            else:
                blank = image.copy()
                if blank.size != (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT):
                    blank = blank.resize(
                        (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                        Image.NEAREST,  # pylint: disable=no-member
                    )
                draw = ImageDraw.Draw(blank)
                draw.rectangle(
                    [(0, 0), (width, height)], outline=background, fill=background
                )

            zoom = float(curStep) / self.steps
            (w, h) = tuple(max(1, int(zoom * x)) for x in (width, height))
            zoomed = image.copy().resize((w, h), Image.BICUBIC)  # pylint: disable=no-member

            zoomed.load()
            iw, ih = zoomed.size
            if (iw, ih) != (0, 0):
                topX, topY, botX, botY = (0, 0, width, height)
                if iw < width:
                    delta = (width - iw) / 2.0
                    topX += delta
                    botX -= delta
                if ih < height:
                    delta = (height - ih) / 2.0
                    topY += delta
                    botY -= delta
                bb = tuple(int(x) for x in (topX, topY, botX, botY))
                blank.paste(zoomed, bb)
            return blank

        self.reset(Vars.NO_DIRECTION, active=False)
        return None
