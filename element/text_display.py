import re

from PIL import Image, ImageDraw, ImageFont

from color import colorString, colorTuple
from element.display import DisplayElement
from global_vars import Vars


class TextDisplayElement(DisplayElement):
    DROP_FRAME_DURATION = 20  # milliseconds, independent of final hold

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
        wordsPerLine=False,
        animationSpeed=20,
    ):
        super().__init__(data, duration, transIn, transOut, source)
        self.fontPath = fontPath
        self._initializeColors(foregroundColor, backgroundColor)
        self.antiAliasing = antiAliasing
        self.adjYText = adjYText
        self.adjHeightText = adjHeightText
        self.wordsPerLine = bool(wordsPerLine)
        self.setAnimationSpeed(animationSpeed)
        self._initializeRuntimeState()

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
            self.wordsPerLine,
            self.animationSpeed,
        )

    def __setstate__(self, value):
        # Earlier pickles stored ten values, without the optional layout mode.
        (
            self.data, self.adjYText, self.adjHeightText, self.duration,
            self.fontPath, self.foregroundColor, self.backgroundColor,
            self.antiAliasing, self.transIn, self.transOut,
        ) = value[:10]
        self.wordsPerLine = bool(value[10]) if len(value) > 10 else False
        self.setAnimationSpeed(value[11] if len(value) > 11 else self.DROP_FRAME_DURATION)
        self._initializeColors(self.foregroundColor, self.backgroundColor)
        if isinstance(self.data, bytes):
            self.data = self.data.decode("utf-8")
        self._initializeRuntimeState()

    def _initializeRuntimeState(self):
        """Initialize non-serialized text layout, cache, and Tk preview state."""
        self.padText = re.sub(".", " ", self.data)
        self.offsetX = 0
        self.textWidth = 0
        self.textHeight = 0
        self.font = None
        self.image = None
        self._clearPreviewReferences()
        self._resetDropProgress()
        self._letterLayout = None
        self._letterLayoutSize = None

    def _resetDropProgress(self):
        """Restart letter animation without discarding the cached layout."""
        self.dropFrame = 0
        self.wordDropDone = False
        self._wordDropCompletionRendered = False
        self._dropStarted = False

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
        payload = {
            "type": "TextDisplayElement", "duration": self.duration,
            "adjYText": self.adjYText, "adjHeightText": self.adjHeightText,
            "foregroundColor": colorString(self.foregroundColor),
            "backgroundColor": colorString(self.backgroundColor),
            "antiAliasing": "true" if self.antiAliasing else "false",
            "fontIndex": Vars.fonts.index(self.fontPath),
            "transIn": self._transitionJson(self.transIn, "No In"),
            "transOut": self._transitionJson(self.transOut, "No Out"),
            "text": str(self.data),
            "wordsPerLine": self.wordsPerLine,
            "animationSpeed": self.animationSpeed,
        }
        self._writeJson(file, payload)

    def getImage(self, first=None, last=False):
        if self.wordsPerLine and (first or last):
            width, height = self._letterLayoutSize or (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT)
            return self._wordDropImage(width, height, self._dropEndFrame(width, height) if last else 0)
        if self.wordsPerLine and self.image is None:
            width, height = self._letterLayoutSize or (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT)
            frame = self._dropEndFrame(width, height) if self.wordDropDone else self.dropFrame
            return self._wordDropImage(width, height, frame)
        return self.image

    def _dropEndFrame(self, width=None, height=None):
        if width is not None and (self._letterLayout is None or self._letterLayoutSize != (width, height)):
            self._letterLayout = self._buildLetterLayout(width, height)
            self._letterLayoutSize = (width, height)
        count = len(self._letterLayout or [])
        return (count - 1) * 4 + 12 if count else 0

    def getDuration(self):
        if not self.wordsPerLine:
            return super().getDuration()
        if self.transIn.active:
            return self.transIn.duration
        if self.transOut.active:
            return self.transOut.duration
        if self.dropFrame < self._dropEndFrame():
            return self.animationSpeed
        return self.duration

    def setAnimationSpeed(self, milliseconds):
        """Set the drop animation frame interval, independent of hold time."""
        self.animationSpeed = max(1, min(200, int(milliseconds)))

    def setWordsPerLine(self, enabled):
        self.wordsPerLine = bool(enabled)
        self.offsetX = 0
        self._resetDropProgress()
        self._invalidateTextImage(font=True)

    def _buildLetterLayout(self, width, height):
        """Lay out each word on its own centered line, fitting the display."""
        words = str(self.data).split()
        if not words:
            return []
        horizontal_margin = max(1, width // 50)
        # Divide the full display height into equally tall word rows.  Scale
        # glyph height independently from width so long words still fill their
        # row vertically without overflowing the display horizontally.
        gap = max(1, round(height * 0.03)) if len(words) > 1 else 0
        available_height = max(1, height - gap * (len(words) - 1))
        font = ImageFont.truetype(self.fontPath, max(2, height * 2))
        resample = Image.Resampling.LANCZOS if self.antiAliasing else Image.Resampling.NEAREST
        letters = []
        row_top = 0
        for row, word in enumerate(words):
            next_top = round((row + 1) * available_height / len(words)) + row * gap
            row_height = max(1, next_top - row_top)
            box = font.getbbox(word)
            raw_width = max(1, box[2] - box[0])
            raw_height = max(1, box[3] - box[1])
            scale_y = row_height / raw_height
            scale_x = min(scale_y, max(1, width - 2 * horizontal_margin) / raw_width)
            line_width = max(1, round(raw_width * scale_x))
            x_origin = (width - line_width) // 2
            y_origin = row_top + self.adjYText
            for index, char in enumerate(word):
                prefix = font.getlength(word[:index])
                char_box = font.getbbox(char)
                cw = max(1, char_box[2] - char_box[0])
                ch = max(1, char_box[3] - char_box[1])
                mask = Image.new('L', (cw, ch))
                ImageDraw.Draw(mask).text((-char_box[0], -char_box[1]), char, font=font, fill=255)
                mask = mask.resize((max(1, round(cw * scale_x)), max(1, round(ch * scale_y))), resample)
                x = x_origin + round((prefix + char_box[0] - box[0]) * scale_x)
                y = y_origin + round((char_box[1] - box[1]) * scale_y)
                letters.append((mask, x, y))
            row_top = next_top + gap
        return letters

    @staticmethod
    def _fallingLetter(mask, x, y, elapsed, display_width, display_height, resample):
        """Start each glyph full-screen, then shrink and move to its final cell.

        The first frame places the character's mask across the entire display;
        the last frame uses the unscaled destination mask exactly.
        """
        duration = 12
        if elapsed >= duration:
            return mask, x, y
        progress = max(0.0, elapsed / duration)
        eased = 1.0 - (1.0 - progress) ** 3
        width = max(1, round(display_width + (mask.width - display_width) * eased))
        height = max(1, round(display_height + (mask.height - display_height) * eased))
        scaled = mask.resize((width, height), resample)
        left = round(x * eased)
        top = round(y * eased)
        return scaled, left, top

    def _wordDropImage(self, width, height, frame):
        size = (width, height)
        if self._letterLayout is None or self._letterLayoutSize != size:
            self._letterLayout = self._buildLetterLayout(width, height)
            self._letterLayoutSize = size
        image = Image.new('RGB', size, self.backgroundColor)
        resample = Image.Resampling.LANCZOS if self.antiAliasing else Image.Resampling.NEAREST
        # Each new letter initially fills the display, then shrinks into its
        # final word/line position. Stagger arrivals in reading order.
        for index, (mask, x, y) in enumerate(self._letterLayout):
            elapsed = frame - index * 4
            if elapsed < 0:
                continue
            falling_mask, left, top = self._fallingLetter(
                mask, x, y, elapsed, width, height, resample
            )
            image.paste(self.foregroundColor, (left, top), falling_mask)
        return image

    def _renderWordDrop(self, width, height):
        self.image = self._wordDropImage(width, height, self.dropFrame)
        return self.image

    def _displayWordDrop(self, display):
        if self.wordDropDone:
            self._wordDropCompletionRendered = True
            return None
        self._dropStarted = True
        if self.transIn.active:
            self.dropFrame = 0
        image = self._renderWordDrop(display.width, display.height)
        if self.transIn.active:
            frame = self._renderTransition(self.transIn, display, image, display.getPrevImage())
            return image if frame is None else frame
        if self.transOut.active:
            frame = self._renderTransition(self.transOut, display, image, display.getNextImage())
            if frame is None:
                self.wordDropDone = True
                self._wordDropCompletionRendered = True
            return frame
        return image

    # return an Image until done and then return None
    def display(self, display):
        if self.wordsPerLine:
            return self._displayWordDrop(display)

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
                    display.getNextImage(),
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
                display.getNextImage(),
                display.getBackgroundColor(),
            )
        return transImage

    def reset(self):
        super().reset()
        self.offsetX = 0
        self._resetDropProgress()

    def setButtonImage(self, width, height):
        width = self._normalizePreviewWidth(width)

        if self.wordsPerLine:
            preview = Image.new("RGB", (width // 2, height), self.backgroundColor)
            for mask, x, y in self._buildLetterLayout(width // 2, height):
                preview.paste(self.foregroundColor, (x, y), mask)
            self._setButtonPreview(preview)
            return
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

        self._setButtonPreview(image)

    # return a Button representation to display in listbox
    def getButton(self, parent, width, height):
        width = self._createButton(parent, width, "%s\t= %d ms\nTransIn\t= %s\nTransOut\t= %s"
            % ("Duration" if self.wordsPerLine else "Speed", self.duration, self.transIn, self.transOut),)
        self.setButtonImage(width, height)
        return self.button

    def _invalidateTextImage(self, font=False, layout=True):
        """Discard rendered pixels and optionally the glyph layout or font."""
        self.image = None
        if layout:
            self._letterLayout = None
        if font:
            self.font = None

    def setAdjYText(self, y):
        self._invalidateTextImage()
        self.adjYText = y

    def setAdjHeightText(self, h):
        self.adjHeightText = h
        self._invalidateTextImage(font=True)

    def setText(self, text):
        self.offsetX = 0  # reset
        self._invalidateTextImage()
        self._resetDropProgress()
        self.data = text
        self.padText = re.sub(".", " ", self.data)

    def setAntiAliasing(self, antiAliasing):
        self.antiAliasing = antiAliasing
        self._invalidateTextImage()

    def setFontPath(self, fontPath):
        self.fontPath = fontPath
        self._invalidateTextImage(font=True)

    def setForegroundColor(self, foregroundColor):
        self.foregroundColor = colorTuple(foregroundColor)
        self._invalidateTextImage(layout=False)

    def setBackgroundColor(self, backgroundColor):
        self.backgroundColor = colorTuple(backgroundColor)
        self._invalidateTextImage(layout=False)

    def stepAnimationForward(self):
        if self.wordsPerLine:
            if self.wordDropDone:
                if self._wordDropCompletionRendered:
                    self.reset()
                return
            if not self._dropStarted:
                return
            if self.transIn.active:
                if self.transIn.atEnd:
                    self.transIn.reset(active=False)
                else:
                    self.transIn.stepAnimationForward()
                return
            end = self._dropEndFrame()
            if self.dropFrame < end:
                self.dropFrame += 1
                return
            if self.transOut.active:
                if self.transOut.atEnd:
                    self.transOut.reset(active=False)
                    self.wordDropDone = True
                else:
                    self.transOut.stepAnimationForward()
                return
            if self.transOut.isNone:
                self.wordDropDone = True
            else:
                self.transOut.reset(active=True)
            return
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
            self.offsetX = min(self.offsetX + Vars.GRID_X_STEP_WIDTH, self.textWidth)
            if self.offsetX == self.textWidth:
                self.transOut.reset()

    def stepAnimationBackward(self):
        if self.wordsPerLine:
            if self.wordDropDone:
                self.wordDropDone = False
                self._wordDropCompletionRendered = False
                if not self.transOut.isNone:
                    self.transOut.reset(Vars.BACKWARDS, active=True)
                return
            if self.transOut.active:
                if self.transOut.atBegin:
                    self.transOut.reset(active=False)
                else:
                    self.transOut.stepAnimationBackward()
                return
            if self.dropFrame > 0:
                self.dropFrame -= 1
                return
            if self.transIn.active:
                self.transIn.stepAnimationBackward()
            else:
                self.transIn.reset(Vars.BACKWARDS, active=True)
            return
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
