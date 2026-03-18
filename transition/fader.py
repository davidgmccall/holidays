from PIL import Image

from global_vars import Vars
from transition.transition import Transition


class Fader(Transition):
    def __init__(
        self,
        duration=20,
        steps=Vars.GRID_X_STEP_WIDTH,
        direction=Vars.TRANSITION_IN,
        useOther=False,
        name="Fader",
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
            self.reset(Vars.NO_DIRECTION, active=True)

            curStep = self.steps - self.step
            if self.direction == Vars.TRANSITION_IN:
                curStep = self.step

            alpha = curStep * 255 // self.steps

            retImage = image.copy().convert("RGBA")

            if retImage.size != (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT):
                retImage = retImage.resize(
                    (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                    Image.NEAREST,  # pylint: disable=no-member
                )
            # retImage.point(lambda p: p * alpha)
            retImage.putalpha(alpha)

            if self.useOther and otherImage is not None:
                otherFaded = otherImage.copy().convert("RGBA")

                if otherFaded.size != (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT):
                    otherFaded = otherFaded.resize(
                        (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                        Image.NEAREST,  # pylint: disable=no-member
                    )

                # otherFaded.point(lambda p: p * (1 - alpha))
                otherFaded.putalpha(255 - alpha)

                retImage = Image.alpha_composite(retImage, otherFaded)
                # retPixels = retImage.load()
                # otherPixels = otherFaded.load()
                # for x in range(width):
                #     for y in range(height):
                #         retPixels[x, y] = tuple(
                #             map(operator.add, retPixels[x, y], otherPixels[x, y])
                #         )
            return retImage

        self.reset(Vars.NO_DIRECTION, active=False)
        return None
