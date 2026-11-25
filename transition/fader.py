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

    def display(self, image, width, height, otherImage=None, background="#000000"):
        if not self.atEnd and not Vars.EDITMODE and image is not None:
            self.reset(Vars.NO_DIRECTION, active=True)

            curStep = self.steps - self.step
            if self.direction == Vars.TRANSITION_IN:
                curStep = self.step

            alpha = curStep * 255 // self.steps

            retImage = self._prepareRGBAImage(image)
            retImage.putalpha(alpha)

            if self.useOther and otherImage is not None:
                otherFaded = self._prepareRGBAImage(otherImage)
                otherFaded.putalpha(255 - alpha)

                retImage = Image.alpha_composite(retImage, otherFaded)
            return retImage

        self.reset(Vars.NO_DIRECTION, active=False)
        return None
