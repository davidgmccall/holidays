# pylint: disable=no-member

import base64
import tempfile
from tkinter import LEFT, Button, W

import cv2
from PIL import Image, ImageDraw, ImageTk

from color import colorString, colorTuple
from element.display import DisplayElement
from global_vars import Vars


class VideoDisplayElement(DisplayElement):
    def __init__(
        self,
        data=None,
        duration=20,
        repeat=1,
        sampling=Image.LANCZOS,
        topColor=None,
        bottomColor=None,
        startIndex=-1,
        stopIndex=-2,
        cropTop=0,
        cropBottom=0,
        cropLeft=0,
        cropRight=0,
        transIn=None,
        transOut=None,
        source=None,
    ):
        DisplayElement.__init__(self, data, duration, transIn, transOut, source)
        self.displayed = self.transIn.isNone and self.transOut.isNone
        self.repeat = repeat
        self.sampling = sampling
        self.startIndex = startIndex
        self.stopIndex = stopIndex
        self.cropTop = cropTop
        self.cropBottom = cropBottom
        self.cropLeft = cropLeft
        self.cropRight = cropRight
        self.__currentRepeat = 0
        self.__video = None
        self.__firstFrame = None
        self.__curFrame = None
        self.__curFrameBBox = None
        self.__lastFrame = None
        self.button = None
        self.buttonVideo = (
            None  # need in class so that it doesn't get gargbage collected too soon
        )

        # black for now
        self.topColor = colorTuple("#000000")
        self.bottomColor = colorTuple("#000000")

        if topColor is None or bottomColor is None:
            # grab color from image
            image, bbox = self.firstFrame
            top = image.crop((bbox[0], bbox[1], bbox[2], bbox[1] + 5))
            tpColor = top.resize((1, 1), Image.LANCZOS).getpixel((0, 0))
            if topColor is None:
                topColor = tpColor

            btm = image.crop((bbox[0], bbox[3] - 5, bbox[2], bbox[3]))
            btmColor = btm.resize((1, 1), Image.LANCZOS).getpixel((0, 0))
            if bottomColor is None:
                bottomColor = btmColor

            # unset first, cur and last frames to use new bottom colors
            self.__firstFrame = None
            self.__curFrame = None
            self.__lastFrame = None

        self.topColor = colorTuple(topColor)
        self.bottomColor = colorTuple(bottomColor)

    def __getstate__(self):
        return (
            self.data,
            self.duration,
            self.topColor,
            self.bottomColor,
            self.repeat,
            self.sampling,
            self.startIndex,
            self.stopIndex,
            self.cropTop,
            self.cropBottom,
            self.cropLeft,
            self.cropRight,
            self.transIn,
            self.transOut,
        )

    def __setstate__(self, value):
        (
            contents,
            self.duration,
            self.topColor,
            self.bottomColor,
            self.repeat,
            self.sampling,
            self.startIndex,
            self.stopIndex,
            self.cropTop,
            self.cropBottom,
            self.cropLeft,
            self.cropRight,
            self.transIn,
            self.transOut,
        ) = value
        self.bottomColor = colorTuple(self.bottomColor)
        self.topColor = colorTuple(self.topColor)
        self.data = contents
        self.displayed = False
        self.__currentRepeat = 0
        self.__video = None
        self.__firstFrame = None
        self.__curFrame = None
        self.__lastFrame = None

    def __repr__(self):
        return (
            "<VideoDisplayElement %d ms,r#=%d,in=%s,out=%s,tc=%s,bc=%s,si=%s,ei=%s,t=%s,b=%s,l=%s,r=%s,s=%s,video=%s>"
            % (
                self.duration,
                self.repeat,
                str(self.transIn),
                str(self.transOut),
                str(self.topColor),
                str(self.bottomColor),
                str(self.startIndex),
                str(self.stopIndex),
                str(self.cropTop),
                str(self.cropBottom),
                str(self.cropLeft),
                str(self.cropRight),
                str(self.sampling),
                str(self.data),
            )
        )

    def dumpJson(self, file):
        video_str = base64.b64encode(self.data)
        file.write(
            f"""  {{
    "type": "VideoDisplayElement",
    "duration": {self.duration},
    "repeat": {self.repeat},
    "sampling": {self.sampling},
    "topColor": "{colorString(self.topColor)}",
    "bottomColor": "{colorString(self.bottomColor)}",
    "transIn": {self.transIn.dumpJson() if self.transIn and self.transIn.name != "No In" else "null"},
    "transOut": {self.transOut.dumpJson() if self.transOut and self.transOut.name != "No Out" else "null"},
    "video": "{video_str.decode("utf-8")}",
    "videoNumFrames": "{int(self.video.get(cv2.CAP_PROP_FRAME_COUNT))}",
    "videoWidth": {self.video.get(cv2.CAP_PROP_FRAME_WIDTH)},
    "videoHeight": {self.video.get(cv2.CAP_PROP_FRAME_HEIGHT)},
    "videoStart": {self.startIndex},
    "videoStop": {self.stopIndex},
    "videoCropTop": {self.cropTop},
    "videoCropBottom": {self.cropBottom},
    "videoCropLeft": {self.cropLeft},
    "videoCropRight": {self.cropRight},
    "source": {"null" if self.source is None else f'"{self.source}"'}
  }}""".encode("utf-8")
        )

    @property
    def video(self):
        if self.__video is None:
            if self.data:
                with tempfile.NamedTemporaryFile() as temp:
                    temp.write(self.data)
                    self.__video = cv2.VideoCapture(temp.name)
                    self.startIndex = max(self.startIndexm, 0)
                    if self.stopIndex < 0:
                        self.stopIndex = int(
                            self.__video.get(cv2.CAP_PROP_FRAME_COUNT) - 1
                        )

        return self.__video

    @property
    def curFrame(self):
        return self.__curFrame

    def __grabCurFrame(self):
        hasFrame, frame = self.video.read()
        image = None
        topX, topY, botX, botY = (0, 0, Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT)
        if hasFrame:
            image = Image.new(
                "RGB",
                (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
                self.bottomColor,
            )

            draw = ImageDraw.Draw(image)
            draw.rectangle(
                [(0, 0), (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT // 2)],
                outline=self.topColor,
                fill=self.topColor,
            )

            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame = Image.fromarray(frame)

            if (
                self.cropTop > 0
                or self.cropBottom > 0
                or self.cropRight > 0
                or self.cropLeft > 0
            ):
                iw, ih = frame.size
                frame = frame.crop(
                    (
                        min(self.cropLeft, iw - 1),
                        min(self.cropTop, ih - 1),
                        max(iw - self.cropRight, 1),
                        max(ih - self.cropBottom, 1),
                    )
                )

            w = Vars.DISPLAY_X_WIDTH
            h = Vars.DISPLAY_Y_HEIGHT
            iw, ih = frame.size
            tries = 0
            while tries < 3 and (iw != w and ih != h):
                scaledH = ih * w // iw
                scaledW = iw * h // ih
                if scaledH <= h:
                    frame = frame.resize((w, scaledH), Image.BICUBIC)
                else:
                    frame = frame.resize((scaledW, h), Image.BICUBIC)

                iw, ih = frame.size
                tries += 1

            topX, topY, botX, botY = (0, 0, w, h)
            if iw < w:
                delta = (w - iw) // 2
                topX += delta
                botX = iw + topX
            if ih < h:
                delta = (h - ih) // 2
                topY += delta
                botY = ih + topY

            image.paste(frame, (topX, topY, botX, botY))

        return image, (topX, topY, botX, botY)

    def convertVideoToImages(self):
        self.video.set(cv2.CAP_PROP_POS_FRAMES, self.startIndex)
        while self.video.get(cv2.CAP_PROP_POS_FRAMES) <= self.stopIndex:
            yield self.__grabCurFrame()

    @property
    def firstFrame(self):
        bbox = self.__curFrameBBox
        if self.__firstFrame is None:
            saveCurIndex = self.video.get(cv2.CAP_PROP_POS_FRAMES)
            self.video.set(cv2.CAP_PROP_POS_FRAMES, self.startIndex)
            self.__firstFrame, bbox = self.__grabCurFrame()
            self.video.set(cv2.CAP_PROP_POS_FRAMES, saveCurIndex)

        return self.__firstFrame, bbox

    @property
    def lastFrame(self):
        bbox = self.__curFrameBBox
        if self.__lastFrame is None:
            saveCurIndex = self.video.get(cv2.CAP_PROP_POS_FRAMES)
            self.video.set(cv2.CAP_PROP_POS_FRAMES, self.stopIndex)
            self.__lastFrame, bbox = self.__grabCurFrame()
            self.video.set(cv2.CAP_PROP_POS_FRAMES, saveCurIndex)

        return self.__lastFrame, bbox

    def getImage(self, first=True, last=False):
        if last:
            return self.lastFrame[0]
        if first:
            return self.firstFrame[0]
        return self.curFrame

    @property
    def currentRepeat(self):
        return self.__currentRepeat

    @property
    def maxIndex(self):
        return int(self.video.get(cv2.CAP_PROP_FRAME_COUNT)) - 1

    @property
    def curIndex(self):
        return self.video.get(cv2.CAP_PROP_POS_FRAMES)

    def setRepeatCnt(self, repeat):
        self.repeat = repeat

    def setStartIndex(self, startIndex):
        self.startIndex = startIndex

    def setStopIndex(self, stopIndex):
        self.stopIndex = stopIndex

    def setCropTop(self, cropTop):
        self.cropTop = cropTop

    def setCropBottom(self, cropBottom):
        self.cropBottom = cropBottom

    def setCropLeft(self, cropLeft):
        self.cropLeft = cropLeft

    def setCropRight(self, cropRight):
        self.cropRight = cropRight

    @property
    def videoWidth(self):
        return self.video.get(cv2.CAP_PROP_FRAME_WIDTH)

    @property
    def videoHeight(self):
        return self.video.get(cv2.CAP_PROP_FRAME_HEIGHT)

    def display(self, display):
        if not self.displayed:
            transVideo = None

            if self.transIn.active:
                transVideo = self.transIn.display(
                    self.firstFrame[0],
                    display.width,
                    display.height,
                    display.getPrevImage(),
                    self.bottomColor,
                )
            if self.transOut.active:
                transVideo = self.transOut.display(
                    self.lastFrame[0],
                    display.width,
                    display.height,
                    display.getNextImage(),
                    self.bottomColor,
                )
            if transVideo is None:
                return self.curFrame

            return transVideo

        transVideo = None
        if self.transOut.active:
            transVideo = self.transOut.display(
                self.lastFrame[0],
                display.width,
                display.height,
                display.getNextImage(),
                self.bottomColor,
            )
        return transVideo

    def setButtonVideo(self, _width, height):
        h = height
        iw, ih = self.firstFrame[0].size
        w = int(h * iw / float(ih))

        btnImage = Image.new("RGBA", (w + 10, h), colorTuple(self.topColor))
        draw = ImageDraw.Draw(btnImage)
        draw.rectangle(
            (w + 1, h // 2, w + 10, h),
            fill=colorTuple(self.bottomColor),
            outline=colorTuple(self.bottomColor),
        )
        draw.line((w + 1, 0, w + 1, h), fill="#00000000", width=5)
        draw.line((w + 1, h // 2, w + 10, h // 2), fill="#00000000", width=5)

        video = self.firstFrame[0].copy()
        orig = video.size
        video = video.resize((w, h), Image.LANCZOS)
        if (w, h) != orig and orig == video.size:
            video = video.resize((w, h), Image.BICUBIC)
        btnImage.paste(video)
        self.buttonVideo = ImageTk.PhotoImage(btnImage)
        self.button.config(image=self.buttonVideo)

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
            text="Duration\t= %d ms  x%d  Start = #%d  Stop = #%d  Crop=(T=#%d,B=#%d,L=#%d,R=#%d)\nTransIn\t= %s\nTransOut\t= %s\nSource\t= %s"
            % (
                self.duration,
                self.repeat,
                self.startIndex,
                self.stopIndex,
                self.cropTop,
                self.cropBottom,
                self.cropLeft,
                self.cropRight,
                self.transIn,
                self.transOut,
                self.source,
            ),
        )
        self.setButtonVideo(width, height)
        return self.button

    def setVideo(self, video):
        self.data = video
        self.displayed = False
        self.__currentRepeat = 0

    def setForegroundColor(self, foregroundColor):
        self.setTopColor(foregroundColor)

    def setTopColor(self, topColor):
        self.topColor = colorTuple(topColor)

        # unset first, cur and last frames to use new bottom colors
        self.__firstFrame = None
        self.__curFrame = None
        self.__lastFrame = None

    def setBackgroundColor(self, backgroundColor):
        self.setBottomColor(backgroundColor)

    def setBottomColor(self, bottomColor):
        self.bottomColor = colorTuple(bottomColor)

        # unset first, cur and last frames to use new bottom colors
        self.__firstFrame = None
        self.__curFrame = None
        self.__lastFrame = None

    def stepAnimationForward(self):
        if self.transIn.active:
            self.displayed = False
            self.video.set(cv2.CAP_PROP_POS_FRAMES, self.startIndex)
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
            self.video.set(cv2.CAP_PROP_POS_FRAMES, self.startIndex)
        elif (
            not self.displayed
            and not self.transOut.isNone
            and self.video.get(cv2.CAP_PROP_POS_FRAMES) > self.stopIndex
        ):
            self.transOut.reset()
        else:
            self.__curFrame, self.__curFrameBBox = self.__grabCurFrame()
            if (
                self.curFrame is None
                or self.video.get(cv2.CAP_PROP_POS_FRAMES) > self.stopIndex
            ):
                self.video.set(cv2.CAP_PROP_POS_FRAMES, self.startIndex)
                self.__currentRepeat += 1
                if self.__currentRepeat >= self.repeat:
                    self.displayed = True
                    self.__currentRepeat = 0
            else:
                self.displayed = False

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
                self.video.set(cv2.CAP_PROP_POS_FRAMES, self.stopIndex)
            else:
                self.transOut.stepAnimationBackward()
        elif (
            not self.displayed
            and int(self.video.get(cv2.CAP_PROP_POS_FRAMES)) == self.startIndex + 1
        ):
            self.transIn.reset(Vars.BACKWARDS)
            if self.transIn.isNone:
                self.transOut.reset(Vars.BACKWARDS)
                self.displayed = self.transOut.isNone
        else:
            index = int(self.video.get(cv2.CAP_PROP_POS_FRAMES))

            if index == self.startIndex and self.__currentRepeat >= self.repeat:
                self.displayed = True
                self.__curFrame = None
                self.__currentRepeat = 0
            else:
                if index == self.startIndex:
                    self.__currentRepeat += 1

                self.displayed = False
                index = (index - 2) % int(
                    self.stopIndex - self.startIndex + 1
                ) + self.startIndex
                self.video.set(cv2.CAP_PROP_POS_FRAMES, index)
                self.__curFrame, self.__curFrameBBox = self.__grabCurFrame()

            if (
                self.curFrame is None
                or self.video.get(cv2.CAP_PROP_POS_FRAMES) > self.stopIndex
            ):
                self.video.set(cv2.CAP_PROP_POS_FRAMES, self.startIndex)
                self.__currentRepeat += 1
                if self.__currentRepeat >= self.repeat:
                    self.displayed = True
                    self.__currentRepeat = 0
