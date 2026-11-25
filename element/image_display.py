import base64
from io import BytesIO

from PIL import Image

from color import colorString, colorTuple
from element.display import DisplayElement
from global_vars import Vars


class ImageDisplayElement(DisplayElement):
    def __init__(
        self,
        data=None,
        duration=1000,
        foregroundColor="#FFFFFF",
        backgroundColor="#000000",
        transIn=None,
        transOut=None,
        source=None,
    ):
        super().__init__(data, duration, transIn, transOut, source)
        self._initializeColors(foregroundColor, backgroundColor)
        self.displayed = self.initiallyDisplayed
        self._clearPreviewReferences()

    def __getstate__(self):
        w, h = self.data.size
        mode = self.data.mode
        return (
            self.data.tobytes(),
            w,
            h,
            mode,
            self.duration,
            self.foregroundColor,
            self.backgroundColor,
            self.transIn,
            self.transOut,
            self.source,
        )

    def __setstate__(self, value):
        (
            contents,
            w,
            h,
            mode,
            self.duration,
            self.foregroundColor,
            self.backgroundColor,
            self.transIn,
            self.transOut,
        ) = value[:9]
        self.source = value[9] if len(value) > 9 else None
        self._initializeColors(self.foregroundColor, self.backgroundColor)
        if isinstance(mode, bytes):
            mode = mode.decode("utf-8")
        self.data = Image.frombytes(mode, (w, h), contents)
        if self.data.size != (
            Vars.PREFERRED_IMAGE_X_WIDTH,
            Vars.PREFERRED_IMAGE_Y_HEIGHT,
        ):
            self.data = self.data.resize(
                (Vars.PREFERRED_IMAGE_X_WIDTH, Vars.PREFERRED_IMAGE_Y_HEIGHT),
                Image.NEAREST,  # pylint: disable=no-member
            )
            self.data.load()
        self.displayed = False
        self._clearPreviewReferences()

    def __repr__(self):
        return "<%s:ImageDisplayElement %d ms,d=%s,in=%s,out=%s,fc=%s,bc=%s,img=%s>" % (
            str(id(self)),
            self.duration,
            str(self.displayed),
            str(self.transIn),
            str(self.transOut),
            str(self.foregroundColor),
            str(self.backgroundColor),
            str(self.data),
        )

    def dumpJson(self, file):
        with BytesIO() as buffered:
            self.data.save(buffered, format="PNG")
            encoded_image = base64.b64encode(buffered.getvalue()).decode("ascii")
        payload = {
            "type": "ImageDisplayElement", "duration": self.duration,
            "foregroundColor": colorString(self.foregroundColor),
            "backgroundColor": colorString(self.backgroundColor),
            "transIn": self._transitionJson(self.transIn, "No In"),
            "transOut": self._transitionJson(self.transOut, "No Out"),
            "img": encoded_image,
            "imgMode": self.data.mode, "imgWidth": self.data.size[0],
            "imgHeight": self.data.size[1], "source": self.source,
        }
        self._writeJson(file, payload)

    def getImage(self, first=True, last=False):
        return self.data

    def display(self, display):
        displayImage = self.data
        if displayImage.size != (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT):
            displayImage = displayImage.resize(
                (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                Image.NEAREST,  # pylint: disable=no-member
            )

        return self.displayTransitionFrame(display, displayImage)

    def setButtonImage(self, width, height):
        self._setButtonPreview(self._buildMediaPreview(
            self.data, height, self.foregroundColor, self.backgroundColor))

    def getButton(self, parent, width, height):
        width = self._createButton(parent, width, "Duration\t= %d ms\nTransIn\t= %s\nTransOut\t= %s\nSource\t= %s"
            % (self.duration, self.transIn, self.transOut, self.source),)
        self.setButtonImage(width, height)
        return self.button

    def reset(self):
        """Restart image playback, including its displayed state."""
        self.resetPlayback()

    def setImage(self, image):
        self.data = image
        self.displayed = False

    def setForegroundColor(self, foregroundColor):
        self.foregroundColor = colorTuple(foregroundColor)

    def setBackgroundColor(self, backgroundColor):
        self.backgroundColor = colorTuple(backgroundColor)
