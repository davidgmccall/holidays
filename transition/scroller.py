from PIL import Image, ImageChops

from global_vars import Vars
from shift_image import shift_image
from transition.transition import Transition


class Scroller(Transition):
    def __init__(
        self,
        duration=20,
        steps=Vars.GRID_X_STEP_WIDTH,
        direction=Vars.TRANSITION_IN,
        xstep=-1,
        ystep=0,
        useOther=False,
        name="Scroller",
    ):
        Transition.__init__(
            self,
            duration=duration,
            steps=steps,
            direction=direction,
            useOther=useOther,
            name=name,
        )
        self.__xstep = xstep
        self.__ystep = ystep

    def __getstate__(self):
        return Transition.__getstate__(self) + (self.__xstep, self.__ystep)

    def __setstate__(self, value):
        base_length = 8 if len(value) == 10 else 7
        super().__setstate__(value[:base_length])
        self.__xstep, self.__ystep = value[base_length:base_length + 2]

    def _jsonPayload(self):
        payload = super()._jsonPayload()
        payload.update({"xstep": self.xstep, "ystep": self.ystep})
        return payload

    @property
    def xstep(self):
        return self.__xstep

    @property
    def ystep(self):
        return self.__ystep

    # return an image until done and then return None
    def display(self, image, width, height, otherImage=None, background="#000000"):
        if not self.atEnd and not Vars.EDITMODE and image is not None:
            self.reset(Vars.NO_DIRECTION, active=True)
            curStep = self.step
            if self.direction == Vars.TRANSITION_IN:
                curStep = self.steps - self.step

            retImage = shift_image(
                image,
                int(self.xstep * float(width) * curStep / self.steps),
                int(self.ystep * float(height) * curStep / self.steps),
            )
            if self.useOther and otherImage is not None:
                if otherImage.size != (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT):
                    otherImage = otherImage.resize(
                        (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                        Image.NEAREST,  # pylint: disable=no-member
                    )

                otherScrolled = shift_image(
                    otherImage,
                    -int(
                        self.xstep * float(width) * (self.steps - curStep) / self.steps
                    ),
                    -int(
                        self.ystep * float(height) * (self.steps - curStep) / self.steps
                    ),
                )
                if (retImage.mode == otherScrolled.mode == "RGB"
                        and retImage.size == otherScrolled.size == (width, height)):
                    # Preserve the exact black color key, including black pixels
                    # in the original image, not just the exposed scroll area.
                    r, g, b = retImage.split()
                    mask = ImageChops.lighter(ImageChops.lighter(r, g), b)
                    retImage.paste(otherScrolled, (0, 0), mask.point([255] + [0] * 255))
                else:
                    retPixels = retImage.load()
                    otherPixels = otherScrolled.load()
                    for x in range(width):
                        for y in range(height):
                            if retPixels[x, y] == (0, 0, 0):
                                retPixels[x, y] = otherPixels[x, y]
            return retImage

        self.reset(Vars.NO_DIRECTION, active=False)
        return None
