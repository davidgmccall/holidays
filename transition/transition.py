import re
import json

from PIL import Image

from global_vars import Vars


class Transition:
    @staticmethod
    def _fitDisplayImage(image):
        """Resize to the configured display size, preserving mode and native-size images."""
        size = (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT)
        if image.size != size:
            return image.resize(size, Image.NEAREST)
        return image

    def _prepareRGBAImage(self, image):
        """Return an independent RGBA image fitted to the display."""
        return self._fitDisplayImage(image.convert("RGBA"))

    def __init__(
        self,
        duration=20,
        steps=Vars.GRID_X_STEP_WIDTH,
        direction=Vars.TRANSITION_IN,
        useOther=False,
        name="No Transition",
    ):
        self.duration = duration
        self.steps = steps
        self.useOther = useOther
        self.__step = 0
        self.__active = False
        self.__name = name
        self.__direction = direction
        self.__isNone = bool(re.match("^no .*", self.__name, re.I))

    # override
    def __getstate__(self):
        return (
            self.duration,
            self.steps,
            self.__name,
            self.__isNone,
            self.__step,
            self.__active,
            self.__direction,
            self.useOther,
        )

    # override
    def __setstate__(self, value):
        if len(value) == 8:
            (
                self.duration,
                self.steps,
                self.__name,
                self.__isNone,
                _,  # Saved animation progress is intentionally discarded.
                self.__active,
                self.__direction,
                self.useOther,
            ) = value
        elif len(value) == 7:
            (
                self.duration,
                self.steps,
                self.__name,
                self.__isNone,
                _,  # Saved animation progress is intentionally discarded.
                self.__active,
                self.__direction,
            ) = value
            self.useOther = False
        else:
            (
                self.duration,
                self.steps,
                self.__name,
                self.__isNone,
                _,  # Saved animation progress is intentionally discarded.
                self.__active,
            ) = value
            self.__direction = Vars.TRANSITION_IN
            self.useOther = False
        self.__step = 0
        if isinstance(self.__name, bytes):
            self.__name = self.__name.decode("utf-8")

    def __repr__(self):
        m = "Blank"
        if self.useOther:
            m = "Image"
        return "<Transition %s, %d ms, #%d, %s>" % (
            self.name,
            self.duration,
            self.steps,
            m,
        )

    def _jsonPayload(self):
        """Return the established transition JSON fields and value types."""
        return {
            "name": self.name,
            "duration": self.duration,
            "direction": "in" if self.direction == Vars.TRANSITION_IN else "out",
            "steps": self.steps,
            "useOther": self.useOther,
        }

    def dumpJson(self):
        return json.dumps(self._jsonPayload(), ensure_ascii=False, indent=2)

    def __str__(self):
        m = "Blank"
        if self.useOther:
            m = "Image"

        if self.isNone:
            return "None"

        return "%s(%d ms, #%d, %s)" % (self.__name, self.duration, self.steps, m)

    def reset(self, direction=Vars.FORWARDS, active=True):
        if not self.__isNone:
            self.__active = active
            if direction == Vars.FORWARDS:
                self.__step = 0
            elif direction == Vars.BACKWARDS:
                self.__step = self.steps
                if active and self.steps != 0:
                    self.__step -= 1

    @property
    def name(self):
        return self.__name

    @property
    def active(self):
        return self.__active

    @property
    def direction(self):
        return self.__direction

    @property
    def isNone(self):
        return self.__isNone

    @property
    def atBegin(self):
        return self.__step == 0

    @property
    def atEnd(self):
        return self.__step >= self.steps

    @property
    def step(self):
        return self.__step

    def setUseOther(self, useOther):
        """ignore"""

    def stepAnimationForward(self):
        self.__step = (self.__step + 1) % (self.steps + 1)

    def stepAnimationBackward(self):
        self.__step = (self.__step - 1) % (self.steps + 1)

    # Return an Image until done and then return None
    # first call to display should set active to True
    # and when None is return active should be False
    # if Vars.EDITMODE is true, return None
    # override
    def display(self, image, width, height, otherImage=None, background="#000000"):  # pylint: disable=unused-argument
        return None  # override -- return None when done
