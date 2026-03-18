from tkinter import LEFT, Button, W

from PIL import Image, ImageDraw, ImageTk

from color import colorString, colorTuple
from element.display import DisplayElement
from global_vars import Vars


class TestDisplayElement(DisplayElement):
    def __init__(
        self,
        data=None,
        duration=1,
        transIn=None,
        transOut=None,
        source=None,
    ):
        DisplayElement.__init__(self, data, duration, transIn, transOut, source)
        self.curX = 0
        self.curY = 0
        self.maxX = 0
        self.maxY = 0
        self.image = None
        self.photoImage = None
        self.backgroundColor = colorTuple("#000000")
        self.button = None
        self.buttonImage = (
            None  # need in class so that it doesn't get gargbage collected too soon
        )

    def __getstate__(self):
        return self.duration

    def __setstate__(self, value):
        self.duration = value
        self.curX = 0
        self.curY = 0
        self.maxX = 0
        self.maxY = 0
        self.image = None
        self.photoImage = None
        self.transIn = None
        self.transOut = None
        self.backgroundColor = colorTuple("#000000")

    def __repr__(self):
        return "<TestDisplayElement %d ms,bc=%s>" % (
            self.duration,
            self.backgroundColor,
        )

    def dumpJson(self, file):
        file.write(
            f"""  {{
    "type": "TestDisplayElement",
    "duration": {self.duration},
    "backgroundColor": "{colorString(self.backgroundColor)}"
  }}""".encode("utf-8")
        )

    def getImage(self, first=True, last=False):
        return self.image

    def display(self, display):
        if self.image is None:
            self.image = Image.new(
                "RGB", (display.width, display.height), self.backgroundColor
            )
            self.maxX = display.width
            self.maxY = display.height

        if self.curY < display.height:
            draw = ImageDraw.Draw(self.image)
            draw.rectangle(
                [(0, 0), (display.width, display.height)],
                outline=self.backgroundColor,
                fill=self.backgroundColor,
            )
            draw.rectangle(
                [
                    (self.curX, self.curY),
                    (self.curX + display.numPixelsX, self.curY + display.numPixelsY),
                ],
                outline="#FF0000",
                fill="#FF0000",
            )
            draw.line(
                [
                    (0, 0),
                    (
                        self.curX + display.numPixelsX / 2,
                        self.curY + display.numPixelsY / 2,
                    ),
                ],
                width=3,
                fill="#FF0000",
            )

            wx = self.curX + display.numPixelsX
            wy = self.curY
            if wx >= display.width:
                wx = 0
                wy += display.numPixelsY
            draw.rectangle(
                [(wx, wy), (wx + display.numPixelsX, wy + display.numPixelsY)],
                outline="#FFFFFF",
                fill="#FFFFFF",
            )
            draw.line(
                [
                    (display.width, 0),
                    (wx + display.numPixelsX / 2, wy + display.numPixelsY / 2),
                ],
                width=3,
                fill="#FFFFFF",
            )
            bx = wx + display.numPixelsX
            by = wy
            if bx >= display.width:
                bx = 0
                by += display.numPixelsY
            draw.rectangle(
                [(bx, by), (bx + display.numPixelsX, by + display.numPixelsY)],
                outline="#0000FF",
                fill="#0000FF",
            )
            draw.line(
                [
                    (0, display.height),
                    (bx + display.numPixelsX / 2, by + display.numPixelsY / 2),
                ],
                width=3,
                fill="#0000FF",
            )

            gx = bx + display.numPixelsX
            gy = by
            if gx >= display.width:
                gx = 0
                gy += display.numPixelsY
            draw.rectangle(
                [(gx, gy), (gx + display.numPixelsX, gy + display.numPixelsY)],
                outline="#00FF00",
                fill="#00FF00",
            )
            draw.line(
                [
                    (display.width, display.height),
                    (gx + display.numPixelsX / 2, gy + display.numPixelsY / 2),
                ],
                width=3,
                fill="#00FF00",
            )
            return self.image

        return None

    def setButtonImage(self, width, height):
        image = Image.new("RGB", (int(width // 2), int(height)), self.backgroundColor)
        w = width / 2.0
        h = height
        draw = ImageDraw.Draw(image)
        draw.rectangle([(0, 0), (w // 4, h)], outline="#FF0000", fill="#FF0000")
        draw.rectangle(
            [(w // 4, 0), (2 * w // 4, h)], outline="#FFFFFF", fill="#FFFFFF"
        )
        draw.rectangle(
            [(2 * w // 4, 0), (3 * w // 4, h)], outline="#0000FF", fill="#0000FF"
        )
        draw.rectangle([(3 * w // 4, 0), (w, h)], outline="#00FF00", fill="#00FF00")
        # image.save("temp.gif")
        # self.buttonImage=PhotoImage(file="temp.gif")
        self.buttonImage = ImageTk.PhotoImage(image)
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
            text="Test Pattern",
        )
        self.setButtonImage(width, height)
        return self.button

    def setBackgroundColor(self, backgroundColor):
        self.backgroundColor = colorTuple(backgroundColor)

    def stepAnimationForward(self):
        if self.curY >= self.maxY:
            self.curX = 0
            self.curY = 0
        elif self.curX >= self.maxX - Vars.GRID_X_STEP_WIDTH:
            self.curX = 0
            self.curY += Vars.GRID_Y_STEP_HEIGHT
        else:
            self.curX += Vars.GRID_X_STEP_WIDTH

    def stepAnimationBackward(self):
        if self.curX <= 0 and self.curY <= 0:
            self.curX = self.maxX
            self.curY = self.maxY
        elif self.curX == self.maxX and self.curY == self.maxY:
            self.curX = self.maxX - Vars.GRID_X_STEP_WIDTH
            self.curY = self.maxY - Vars.GRID_Y_STEP_HEIGHT
        elif self.curX <= 0:
            self.curX = self.maxX - Vars.GRID_X_STEP_WIDTH
            self.curY -= Vars.GRID_Y_STEP_HEIGHT
        else:
            self.curX -= Vars.GRID_X_STEP_WIDTH
