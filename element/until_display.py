import math
from datetime import datetime, date
from time_utils import calendar_date

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from color import colorString, colorTuple
from element.display import DisplayElement
from global_vars import Vars


class UntilDisplayElement(DisplayElement):
    LINE_SPACING_RATIO = 0.03
    UNTIL_HEIGHT_RATIO = 0.60
    UNTIL_MAX_WIDTH_RATIO = 0.60
    def __init__(
        self,
        data=None,
        duration=100,
        fontPath=Vars.fonts[0],
        foregroundColor="#FFFFFF",
        backgroundColor="#000000",
        adjYText=0,
        antiAliasing=False,
        transIn=None,
        transOut=None,
        source=None,
        holidayName="holiday",
    ):
        if data is None:
            data = date.today()
        super().__init__(calendar_date(data), duration, transIn, transOut, source)
        self.holidayName = str(holidayName or "holiday").strip() or "holiday"
        self.fontPath = fontPath
        self._initializeColors(foregroundColor, backgroundColor)
        self.antiAliasing = antiAliasing if isinstance(antiAliasing, bool) else str(antiAliasing).lower() == "true"
        self.adjYText = adjYText
        self._initializeRuntimeState()

    def __getstate__(self):
        return (
            self.data,
            self.adjYText,
            0,  # legacy pickle slot: unused adjusted text height
            self.duration,
            self.fontPath,
            self.foregroundColor,
            self.backgroundColor,
            self.antiAliasing,
            self.transIn,
            self.transOut,
            self.holidayName,
        )

    def __setstate__(self, value):
        if len(value) == 10:  # compatibility with earlier saved displays
            value = (*value, "holiday")
        (
            self.data,
            self.adjYText,
            _legacy_adj_height,
            self.duration,
            self.fontPath,
            self.foregroundColor,
            self.backgroundColor,
            self.antiAliasing,
            self.transIn,
            self.transOut,
            self.holidayName,
        ) = value
        self.data = calendar_date(self.data)
        self._initializeColors(self.foregroundColor, self.backgroundColor)
        self._initializeRuntimeState()

    def _initializeRuntimeState(self):
        """Initialize non-serialized countdown cache and Tk preview state."""
        self.displayed = self.initiallyDisplayed
        self.lastRenderedText = None
        self.image = None
        self._glowMask = None
        self._glowFrame = 0
        self._glowCacheMask = None
        self._glowCache = {}
        self._clearPreviewReferences()

    def __repr__(self):
        return (
            "<UntilDisplayElement %d ms,adjY=%d,in=%s,out=%s,fc=%s,bc=%s,img=%s>"
            % (
                self.duration,
                self.adjYText,
                str(self.transIn),
                str(self.transOut),
                str(self.foregroundColor),
                str(self.backgroundColor),
                str(self.data),
            )
        )

    def dumpJson(self, file):
        # Preserve the existing .hol schema, including legacy string booleans.
        # Transition objects supply JSON fragments via their existing API.
        payload = {
            "type": "UntilDisplayElement",
            "duration": self.duration,
            "adjYText": self.adjYText,
            "foregroundColor": colorString(self.foregroundColor),
            "backgroundColor": colorString(self.backgroundColor),
            "antiAliasing": "true" if self.antiAliasing else "false",
            "fontIndex": Vars.fonts.index(self.fontPath),
            "transIn": self._transitionJson(self.transIn, "No In"),
            "transOut": self._transitionJson(self.transOut, "No Out"),
            "date": f"{self.data.month:02d}/{self.data.day:02d}",
            "holidayName": self.holidayName,
        }
        self._writeJson(file, payload)

    def getDaysUntil(self, today=None):
        """Calendar days to the next annual occurrence of the holiday."""
        if today is None:
            today = date.today()
        if isinstance(today, datetime):
            today = today.date()
        target = self.data
        # Find the first valid occurrence on or after today (handles Feb 29).
        for year in range(today.year, today.year + 9):
            try:
                occurrence = date(year, target.month, target.day)
            except ValueError:
                continue
            if occurrence >= today:
                return (occurrence - today).days
        raise ValueError("Could not find next holiday occurrence")

    def getCountdownText(self):
        days = self.getDaysUntil()
        return (f"Today is {self.holidayName}" if days == 0
                else f"{days} {'day' if days == 1 else 'days'} until {self.holidayName}")

    def getImage(self, first=True, last=False):
        return self.image

    def _renderCountdownImage(self, width, height, return_mask=False):
        """Render a three-line countdown, scaled to the complete display."""
        width, height = max(1, int(width)), max(1, int(height))
        countdown = self.getCountdownText()
        if countdown.startswith("Today is "):
            lines = ("Today is", self.holidayName)
        else:
            days = self.getDaysUntil()
            lines = (f"{days} {'Day' if days == 1 else 'Days'}", "Until", self.holidayName)
        image = Image.new("RGB", (width, height), self.backgroundColor)
        draw = ImageDraw.Draw(image)
        glow_mask = Image.new("L", (width, height), 0) if return_mask else None
        margin_x = max(2, width // 50)
        margin_y = max(2, height // 80)
        gap = max(4, round(height * self.LINE_SPACING_RATIO))  # 3% of display height between lines
        usable_width = max(1, width - 2 * margin_x)
        usable_height = max(1, height - 2 * margin_y - (len(lines) - 1) * gap)
        # Every line has the same *visible glyph height*, not merely the
        # same allocated band height. Fit width by scaling horizontally when
        # necessary, so long holiday names cannot make their line shorter.
        line_scales = [self.UNTIL_HEIGHT_RATIO if line == "Until" else 1.0 for line in lines]
        base_height = usable_height / sum(line_scales)
        line_heights = [max(1, round(base_height * scale)) for scale in line_scales]
        # Keep rounding from pushing the last line outside the display.
        line_heights[-1] = max(1, usable_height - sum(line_heights[:-1]))
        band_top = margin_y
        draw.fontmode = "0" if self.antiAliasing else "1"
        font = ImageFont.truetype(self.fontPath, max(2, height * 2))
        for index, line in enumerate(lines):
            box = draw.textbbox((0, 0), line, font=font)
            glyph_width = max(1, box[2] - box[0])
            glyph_height = max(1, box[3] - box[1])
            mask = Image.new("L", (glyph_width, glyph_height), 0)
            ImageDraw.Draw(mask).text((-box[0], -box[1]), line, font=font, fill=255)
            # Crop to actual ink so ascenders/descenders do not change the
            # rendered height from one line to the next.
            ink_box = mask.getbbox()
            if ink_box:
                mask = mask.crop(ink_box)
            target_height = line_heights[index]
            scaled_width = max(1, round(mask.width * target_height / mask.height))
            # Keep "Until" narrower than the other lines; never fill the display width.
            max_line_width = round(usable_width * self.UNTIL_MAX_WIDTH_RATIO) if line == "Until" else usable_width
            scaled_width = min(max_line_width, scaled_width)
            resample = Image.Resampling.LANCZOS if self.antiAliasing else Image.Resampling.NEAREST
            mask = mask.resize((scaled_width, target_height), resample)
            x = (width - scaled_width) // 2
            y = round(band_top + self.adjYText)
            band_top += target_height + gap
            image.paste(self.foregroundColor, (x, y), mask)
            if glow_mask is not None:
                glow_mask.paste(mask, (x, y))
        return (image, glow_mask) if return_mask else image

    def _renderGlowFrame(self):
        """Animate a pronounced two-layer halo and a drifting drop shadow."""
        if self._glowMask is None:
            return self.image
        width, height = self.image.size
        scale = min(width, height)
        phase = self._glowFrame * (2 * math.pi / 48)
        pulse = (1 + math.sin(phase)) / 2
        mask = self._glowMask

        # Cache only radius-dependent masks, not complete RGB frames.
        # A new glyph mask invalidates all derived pixels.
        if self._glowCacheMask is not mask:
            self._glowCacheMask = mask
            self._glowCache = {}

        # Keep the shadow visible even on a black background by giving it a
        # colored edge. Its offset moves slowly to suggest changing light.
        shadow_x = max(1, round(scale * (0.018 + 0.009 * math.sin(phase))))
        shadow_y = max(1, round(scale * (0.025 + 0.009 * math.cos(phase))))
        shadow_mask = ImageChops.offset(mask, shadow_x, shadow_y)
        # ImageChops.offset wraps; erase wrapped pixels rather than showing
        # shadows on the opposite side of the display.
        shadow_mask.paste(0, (0, 0, shadow_x, height))
        shadow_mask.paste(0, (0, 0, width, shadow_y))
        shadow_blur = shadow_mask.filter(ImageFilter.GaussianBlur(max(1, round(scale * 0.012))))
        shadow_color = tuple(min(255, round(c * 0.30 + 65)) for c in self.foregroundColor[:3])

        # Keep glow outside the letter silhouettes. The original glyphs are
        # composited last, so no blurred layer can soften their interiors.
        broad_radius = max(2, round(scale * (0.020 + 0.007 * pulse)))
        tight_radius = max(1, round(scale * (0.005 + 0.002 * pulse)))
        broad = self._cachedHalo(mask, broad_radius)
        tight = self._cachedHalo(mask, tight_radius)
        broad = broad.point(lambda v: min(255, round(v * (1.0 + 0.65 * pulse))))
        tight = tight.point(lambda v: min(255, round(v * (1.2 + 0.5 * pulse))))

        result = Image.new("RGB", self.image.size, self.backgroundColor)
        result.paste(shadow_color, (0, 0), shadow_blur)
        result.paste(self.foregroundColor, (0, 0), broad)
        result.paste(self.foregroundColor, (0, 0), tight)
        # Restore original anti-aliased glyph pixels exactly, not merely the
        # fully opaque center of each letter.
        result.paste(self.image, (0, 0), mask.point(lambda v: 255 if v else 0))
        return result

    def _cachedHalo(self, mask, radius):
        if radius not in self._glowCache:
            self._glowCache[radius] = ImageChops.subtract(
                mask.filter(ImageFilter.GaussianBlur(radius)), mask
            )
        return self._glowCache[radius]

    # Return None when the outgoing transition completes, so the playlist
    # can advance to the next display element.
    def display(self, display):
        text = self.getCountdownText()
        size = (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT)
        if (text != self.lastRenderedText or self.image is None
                or self.image.size != size):
            self.lastRenderedText = text
            self.image, self._glowMask = self._renderCountdownImage(*size, return_mask=True)
        return self.displayTransitionFrame(display, self._renderGlowFrame())

    def stepAnimationForward(self):
        super().stepAnimationForward()
        self._glowFrame += 1

    def stepAnimationBackward(self):
        super().stepAnimationBackward()
        self._glowFrame -= 1

    def setButtonImage(self, width, height):
        width = self._normalizePreviewWidth(width)
        image = self._renderCountdownImage(width // 2, height)
        self._setButtonPreview(image)

    def getButton(self, parent, width, height):
        width = self._createButton(parent, width, "Duration\t= %d ms\nTransIn\t= %s\nTransOut\t= %s"
            % (self.duration, self.transIn, self.transOut),)
        self.setButtonImage(width, height)
        return self.button

    def _invalidateCountdownImage(self, text=False):
        """Discard cached countdown pixels and optionally its text key."""
        self.image = None
        self._glowMask = None
        self._glowCacheMask = None
        self._glowCache.clear()
        if text:
            self.lastRenderedText = None

    def setAdjYText(self, y):
        self.adjYText = y
        self._invalidateCountdownImage()

    def setHolidayName(self, name):
        self.holidayName = str(name).strip() or "holiday"
        self._invalidateCountdownImage(text=True)

    def setDate(self, date):
        value = calendar_date(date)
        self._invalidateCountdownImage(text=True)
        self.data = value

    def setAntiAliasing(self, antiAliasing):
        self.antiAliasing = antiAliasing if isinstance(antiAliasing, bool) else str(antiAliasing).lower() == "true"
        self._invalidateCountdownImage()

    def setFontPath(self, fontPath):
        self.fontPath = fontPath
        self._invalidateCountdownImage()

    def setForegroundColor(self, foregroundColor):
        self.foregroundColor = colorTuple(foregroundColor)
        self._invalidateCountdownImage()

    def setBackgroundColor(self, backgroundColor):
        self.backgroundColor = colorTuple(backgroundColor)
        self._invalidateCountdownImage()

    def reset(self):
        self.resetPlayback()
        self._glowFrame = 0
        self._invalidateCountdownImage(text=True)
