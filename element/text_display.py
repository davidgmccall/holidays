import re
from tkinter import LEFT, Button, W

from PIL import Image, ImageDraw, ImageFont, ImageTk

from color import colorString, colorTuple
from element.display import DisplayElement
from global_vars import Vars


class TextDisplayElement(DisplayElement):
    def __init__(
        self,
        data="aBc",
        duration=100,
        fontPath=Vars.fonts[0],
        foregroundColor="#FFFFFF",
        backgroundColor="#000000",
        adjYText=0,
        adjHeightText=0,
        antiAliasing=False,
        transIn=None,
        transOut=None,
        source=None,
    ):
        DisplayElement.__init__(self, data, duration, transIn, transOut, source)
        self.duration = duration
        self.fontPath = fontPath
        self.foregroundColor = colorTuple(foregroundColor)
        self.backgroundColor = colorTuple(backgroundColor)
        self.antiAliasing = antiAliasing
        self.padText = re.sub(".", " ", self.data)
        self.offsetX = 0
        self.adjYText = adjYText
        self.adjHeightText = adjHeightText
        self.textWidth = 0
        self.textHeight = 0
        self.font = None
        self.image = None
        self.photoImage = None
        self.button = None
        self.buttonImage = (
            None  # need in class so that it doesn't get gargbage collected too soon
        )

    def __getstate__(self):
        return (
            self.data,
            self.adjYText,
            self.adjHeightText,
            self.duration,
            self.fontPath,
            self.foregroundColor,
            self.backgroundColor,
            self.antiAliasing,
            self.transIn,
            self.transOut,
        )

    def __setstate__(self, value):
        (
            self.data,
            self.adjYText,
            self.adjHeightText,
            self.duration,
            self.fontPath,
            self.foregroundColor,
            self.backgroundColor,
            self.antiAliasing,
            self.transIn,
            self.transOut,
        ) = value
        self.backgroundColor = colorTuple(self.backgroundColor)
        self.foregroundColor = colorTuple(self.foregroundColor)
        if isinstance(self.data, bytes):
            self.data = self.data.decode("utf-8")
        self.padText = re.sub(".", " ", self.data)
        self.offsetX = 0
        self.textWidth = 0
        self.textHeight = 0
        self.font = None
        self.image = None
        self.photoImage = None

    def __repr__(self):
        return (
            "<TextDisplayElement %d ms,adjY=%d,adjH=%d,in=%s,out=%s,fc=%s,bc=%s,img=%s>"
            % (
                self.duration,
                self.adjYText,
                self.adjHeightText,
                str(self.transIn),
                str(self.transOut),
                str(self.foregroundColor),
                str(self.backgroundColor),
                str(self.data),
            )
        )

    def dumpJson(self, file):
        file.write(
            f"""  {{
    "type": "TextDisplayElement",
    "duration": {self.duration},
    "adjYText": {self.adjYText},
    "adjHeightText": {self.adjHeightText},
    "foregroundColor": "{colorString(self.foregroundColor)}",
    "backgroundColor": "{colorString(self.backgroundColor)}",
    "antiAliasing": "{"true" if self.antiAliasing else "false"}",
    "fontIndex": {Vars.fonts.index(self.fontPath)},
    "transIn": {self.transIn.dumpJson() if self.transIn and self.transIn.name != "No In" else "null"},
    "transOut": {self.transOut.dumpJson() if self.transOut and self.transOut.name != "No Out" else "null"},
    "text": "{str(self.data)}"
  }}""".encode("utf-8")
        )

    def getImage(self, first=True, last=False):
        return self.image

    # return an Image until done and then return None
    def display(self, display):
        if self.font is None:
            self.font = ImageFont.truetype(
                self.fontPath, display.height + self.adjHeightText
            )
        if self.image is None:
            self.image = Image.new(
                "RGB",
                (display.width * 3, display.height),
                colorTuple(self.backgroundColor),
            )
            draw = ImageDraw.Draw(self.image)
            (left, top, right, bottom) = draw.textbbox(
                (0, 0), self.data, self.font, anchor="la"
            )
            self.textWidth = right - left
            self.textHeight = bottom - top
            self.textWidth -= display.numPixelsX
            self.textWidth = max(self.textWidth, 0)

        draw.rectangle(
            [(0, 0), (display.width * 3, display.height)],
            outline=colorTuple(self.backgroundColor),
            fill=colorTuple(self.backgroundColor),
        )

        text = "%s%s" % (self.data, self.padText)
        ofy = 0
        ofx = 0
        if display.height <= self.textHeight:
            ofy = display.height - self.textHeight

        ofy += self.adjYText

        if self.offsetX >= 0:
            ofx = -self.offsetX

        if self.antiAliasing:
            draw.fontmode = "0"  # turn on anti aliasing
        else:
            draw.fontmode = "1"  # turn off anti aliasing

        draw.text(
            (ofx, ofy), text, font=self.font, fill=colorTuple(self.foregroundColor)
        )

        if (self.offsetX < self.textWidth and self.offsetX >= 0) or (
            self.offsetX == 0 and self.textWidth == 0
        ):
            transImage = None
            if self.transIn.active:
                transImage = self.transIn.display(
                    self.image,
                    display.width,
                    display.height,
                    display.getPrevImage(),
                    display.getBackgroundColor(),
                )
            if self.transOut.active:
                transImage = self.transOut.display(
                    self.image,
                    display.width,
                    display.height,
                    display.getPrevImage(),
                    display.getBackgroundColor(),
                )
            if transImage is None:
                return self.image

            return transImage

        transImage = None
        if self.transOut.active:
            transImage = self.transOut.display(
                self.image,
                display.width,
                display.height,
                display.getPrevImage(),
                display.getBackgroundColor(),
            )
        return transImage

    def setButtonImage(self, width, height):
        if isinstance(width, str):
            width = int(width)
        width = max(width, 100)

        image = Image.new("RGB", (width // 2, height), colorTuple(self.backgroundColor))
        font = ImageFont.truetype(self.fontPath, height)
        draw = ImageDraw.Draw(image)
        draw.rectangle(
            [(0, 0), (width, height)],
            outline=colorString(self.backgroundColor),
            fill=colorString(self.backgroundColor),
        )
        (_left, top, _right, bottom) = draw.textbbox(
            (0, 0), self.data, font, anchor="la"
        )
        text = "%s%s" % (self.data, self.padText)
        ofy = height - (bottom - top)
        ofx = 0

        if self.antiAliasing:
            draw.fontmode = "0"
        else:
            draw.fontmode = "1"

        draw.text((ofx, ofy), text, font=font, fill=colorString(self.foregroundColor))

        # image.save("temp.gif")
        # self.buttonImage=PhotoImage(file="temp.gif")
        self.buttonImage = ImageTk.PhotoImage(image)
        self.button.config(image=self.buttonImage)

    # return a Button representation to display in listbox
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
            text="Speed\t= %d ms\nTransIn\t= %s\nTransOut\t= %s"
            % (self.duration, self.transIn, self.transOut),
        )
        self.setButtonImage(width, height)
        return self.button

    def setAdjYText(self, y):
        self.adjYText = y

    def setAdjHeightText(self, h):
        self.adjHeightText = h
        self.font = None
        self.image = None
        self.photoImage = None

    def setText(self, text):
        self.offsetX = 0  # reset
        self.image = None
        self.photoImage = None
        self.data = text
        self.padText = re.sub(".", " ", self.data)

    def setAntiAliasing(self, antiAliasing):
        self.antiAliasing = antiAliasing

    def setFontPath(self, fontPath):
        self.fontPath = fontPath
        self.font = None

    def setForegroundColor(self, foregroundColor):
        self.foregroundColor = colorTuple(foregroundColor)

    def setBackgroundColor(self, backgroundColor):
        self.backgroundColor = colorTuple(backgroundColor)

    def stepAnimationForward(self):
        if self.transIn.active:
            if self.transIn.atEnd:
                self.transIn.reset(active=False)
                self.transOut.reset(active=False)
            else:
                self.transIn.stepAnimationForward()
        elif self.transOut.active:
            self.transOut.stepAnimationForward()
        elif not self.transOut.active and self.transOut.atEnd:
            self.transIn.reset()
            active = self.transOut.isNone
            self.transOut.reset(active=active)
            self.offsetX = 0
        elif self.offsetX == self.textWidth:
            self.transOut.reset()
            active = self.transOut.isNone
            self.transIn.reset(active=active)
            if self.textWidth != 0 or self.transIn.active:
                self.offsetX = 0
            else:
                self.offsetX = -Vars.GRID_X_STEP_WIDTH
        else:
            self.offsetX = (self.offsetX + Vars.GRID_X_STEP_WIDTH) % (
                self.textWidth + Vars.GRID_X_STEP_WIDTH
            )
            if self.offsetX == self.textWidth:
                self.transOut.reset()

    def stepAnimationBackward(self):
        if self.transIn.active:
            if self.transIn.atBegin:
                if self.textWidth == 0:
                    self.offsetX = -Vars.GRID_X_STEP_WIDTH
                else:
                    self.offsetX = self.textWidth
                    self.transIn.reset(Vars.BACKWARDS, active=False)
                    self.transOut.reset(Vars.BACKWARDS)
            else:
                self.offsetX = 0
                self.transIn.stepAnimationBackward()
        elif self.transOut.active:
            if self.transOut.atBegin:
                self.transIn.reset(Vars.BACKWARDS, active=False)
                self.transOut.reset(Vars.BACKWARDS, active=False)
                self.offsetX = self.textWidth - Vars.GRID_X_STEP_WIDTH
            else:
                self.transOut.stepAnimationBackward()
        elif self.offsetX == 0 or (
            self.offsetX == -Vars.GRID_X_STEP_WIDTH and self.textWidth == 0
        ):
            self.transIn.reset(Vars.BACKWARDS)
            if self.transIn.isNone:
                self.transOut.reset(Vars.BACKWARDS)
                if self.textWidth == 0:
                    if self.offsetX == -Vars.GRID_X_STEP_WIDTH:
                        self.offsetX = 0
                    else:
                        self.offsetX = -Vars.GRID_X_STEP_WIDTH
                else:
                    self.offsetX = self.textWidth
            else:
                if self.offsetX == -Vars.GRID_X_STEP_WIDTH:
                    self.offsetX = 0
                else:
                    self.offsetX = -Vars.GRID_X_STEP_WIDTH
        else:
            self.offsetX = (self.offsetX - Vars.GRID_X_STEP_WIDTH) % (
                self.textWidth + Vars.GRID_X_STEP_WIDTH
            )
