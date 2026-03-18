import base64
from io import BytesIO
from tkinter import LEFT, Button, W

from PIL import Image, ImageDraw, ImageTk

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
        DisplayElement.__init__(self, data, duration, transIn, transOut, source)
        self.foregroundColor = colorTuple(foregroundColor)
        self.backgroundColor = colorTuple(backgroundColor)
        self.displayed = self.transIn.isNone and self.transOut.isNone
        self.button = None
        self.buttonImage = (
            None  # need in class so that it doesn't get gargbage collected too soon
        )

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
        ) = value
        self.backgroundColor = colorTuple(self.backgroundColor)
        self.foregroundColor = colorTuple(self.foregroundColor)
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
            )  # BILINEAR)#ANTIALIAS)
            self.data.load()
        self.displayed = False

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
        buffered = BytesIO()
        self.data.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue())
        file.write(
            f"""  {{
    "type": "ImageDisplayElement",
    "duration": {self.duration},
    "foregroundColor": "{colorString(self.foregroundColor)}",
    "backgroundColor": "{colorString(self.backgroundColor)}",
    "transIn": {self.transIn.dumpJson() if self.transIn and self.transIn.name != "No In" else "null"},
    "transOut": {self.transOut.dumpJson() if self.transOut and self.transOut.name != "No Out" else "null"},
    "img": "{img_str.decode("utf-8")}",
    "imgMode": "{self.data.mode}",
    "imgWidth": {self.data.size[0]},
    "imgHeight": {self.data.size[1]},
    "source": {"null" if self.source is None else f'"{self.source}"'}
  }}""".encode("utf-8")
        )

    def getImage(self, first=True, last=False):
        return self.data

    def display(self, display):
        displayImage = self.data
        if displayImage.size != (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT):
            displayImage = displayImage.resize(
                (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                Image.NEAREST,  # pylint: disable=no-member
            )

        if not self.displayed:
            transImage = None

            if self.transIn.active:
                transImage = self.transIn.display(
                    displayImage,
                    display.width,
                    display.height,
                    display.getPrevImage(),
                    display.getBackgroundColor(),
                )
            if self.transOut.active:
                transImage = self.transOut.display(
                    displayImage,
                    display.width,
                    display.height,
                    display.getNextImage(),
                    display.getBackgroundColor(),
                )
            if transImage is None:
                return displayImage

            return transImage

        transImage = None
        if self.transOut.active:
            transImage = self.transOut.display(
                displayImage,
                display.width,
                display.height,
                display.getNextImage(),
                display.getBackgroundColor(),
            )
        return transImage

    def setButtonImage(self, width, height):
        h = height
        iw, ih = self.data.size
        w = int(h * iw / float(ih))

        btnImage = Image.new("RGBA", (w + 10, h), colorTuple(self.foregroundColor))
        draw = ImageDraw.Draw(btnImage)
        draw.rectangle(
            (w + 1, h // 2, w + 10, h),
            fill=colorTuple(self.backgroundColor),
            outline=colorTuple(self.backgroundColor),
        )
        draw.line((w + 1, 0, w + 1, h), fill="#00000000", width=5)
        draw.line((w + 1, h // 2, w + 10, h // 2), fill="#00000000", width=5)

        image = self.data.copy()
        orig = image.size
        image = image.resize((w, h), Image.LANCZOS)  # pylint: disable=no-member
        if (w, h) != orig and orig == image.size:
            image = image.resize((w, h), Image.BICUBIC)  # pylint: disable=no-member
        btnImage.paste(image)
        self.buttonImage = ImageTk.PhotoImage(btnImage)
        self.button.config(image=self.buttonImage)

    def getButton(self, parent, width, height):
        if isinstance(width, str):
            width = int(width)
        width = max(width, 100)
        self.button = Button(
            parent,
            anchor=W,
            padx=5,
            pady=5,
            compound=LEFT,
            justify=LEFT,
            text="Duration\t= %d ms\nTransIn\t= %s\nTransOut\t= %s\nSource\t= %s"
            % (self.duration, self.transIn, self.transOut, self.source),
        )
        self.setButtonImage(width, height)
        return self.button

    def setImage(self, image):
        self.data = image
        self.displayed = False

    def setForegroundColor(self, foregroundColor):
        self.foregroundColor = colorTuple(foregroundColor)

    def setBackgroundColor(self, backgroundColor):
        self.backgroundColor = colorTuple(backgroundColor)

    def stepAnimationForward(self):
        if self.transIn.active:
            self.displayed = False
            if self.transIn.atEnd:
                self.transIn.reset(active=False)
                self.transOut.reset(active=False)
            else:
                self.transIn.stepAnimationForward()
        elif self.transOut.active:
            self.displayed = True
            self.transOut.stepAnimationForward()
        elif not self.transOut.active and self.transOut.atEnd:
            self.transIn.reset()
            active = self.transOut.isNone
            self.transOut.reset(active=active)
            self.displayed = False
        elif not self.displayed and not self.transOut.isNone:
            self.transOut.reset()
        else:
            self.displayed = not self.displayed
            if self.displayed:
                active = self.transOut.isNone
                self.transIn.reset(active=active)
                self.transOut.reset()

    def stepAnimationBackward(self):
        if self.transIn.active:
            if self.transIn.atBegin:
                self.displayed = not self.transOut.isNone
                self.transIn.reset(Vars.BACKWARDS, active=False)
                self.transOut.reset(Vars.BACKWARDS)
            else:
                self.displayed = False
                self.transIn.stepAnimationBackward()
        elif self.transOut.active:
            if self.transOut.atBegin:
                self.transIn.reset(Vars.BACKWARDS, active=False)
                self.transOut.reset(Vars.BACKWARDS, active=False)
                self.displayed = False
            else:
                self.transOut.stepAnimationBackward()
        elif not self.displayed:
            self.transIn.reset(Vars.BACKWARDS)
            if self.transIn.isNone:
                self.transOut.reset(Vars.BACKWARDS)
                self.displayed = self.transOut.isNone
        else:
            self.displayed = not self.displayed
