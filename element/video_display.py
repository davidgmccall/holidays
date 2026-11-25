# pylint: disable=no-member

import base64
import tempfile

import cv2
from PIL import Image, ImageDraw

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
        super().__init__(data, duration, transIn, transOut, source)
        self.displayed = self.initiallyDisplayed
        self.repeat = repeat
        self.sampling = sampling
        self.startIndex = startIndex
        self.stopIndex = stopIndex
        self.cropTop = cropTop
        self.cropBottom = cropBottom
        self.cropLeft = cropLeft
        self.cropRight = cropRight
        self._initializeRuntimeState()


        # black for now
        self.topColor = colorTuple("#000000")
        self.bottomColor = colorTuple("#000000")

        if topColor is None or bottomColor is None:
            # grab color from image
            image, bbox = self.firstFrame
            if image is None or bbox is None:
                raise ValueError("Unable to decode first video frame for color sampling")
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

    def _initializeRuntimeState(self):
        """Reset decoded-video caches and transient Tk preview references."""
        self._backgroundKey = None
        self._backgroundImage = None
        self.__currentRepeat = 0
        self.__video = None
        self.__firstFrame = None
        self.__curFrame = None
        self.__curFrameBBox = None
        self.__lastFrame = None
        self._clearPreviewReferences()
        self.buttonVideo = None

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
            self.source,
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
        ) = value[:14]
        self.source = value[14] if len(value) > 14 else None
        self.bottomColor = colorTuple(self.bottomColor)
        self.topColor = colorTuple(self.topColor)
        self.data = contents
        self.displayed = False
        self._initializeRuntimeState()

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
        payload = {
            "type": "VideoDisplayElement", "duration": self.duration,
            "repeat": self.repeat, "sampling": self.sampling,
            "topColor": colorString(self.topColor),
            "bottomColor": colorString(self.bottomColor),
            "transIn": self._transitionJson(self.transIn, "No In"),
            "transOut": self._transitionJson(self.transOut, "No Out"),
            "video": base64.b64encode(self.data).decode("ascii"),
            "videoNumFrames": str(int(self.video.get(cv2.CAP_PROP_FRAME_COUNT))),
            "videoWidth": self.video.get(cv2.CAP_PROP_FRAME_WIDTH),
            "videoHeight": self.video.get(cv2.CAP_PROP_FRAME_HEIGHT),
            "videoStart": self.startIndex, "videoStop": self.stopIndex,
            "videoCropTop": self.cropTop, "videoCropBottom": self.cropBottom,
            "videoCropLeft": self.cropLeft, "videoCropRight": self.cropRight,
            "source": self.source,
        }
        self._writeJson(file, payload)

    @property
    def video(self):
        if self.__video is None:
            if self.data:
                with tempfile.NamedTemporaryFile() as temp:
                    temp.write(self.data)
                    temp.flush()
                    try:
                        self.__video = cv2.VideoCapture(temp.name)
                        if self.__video is None or not self.__video.isOpened():
                            raise ValueError("Unable to open video data")
                        frame_count = int(self.__video.get(cv2.CAP_PROP_FRAME_COUNT))
                        start, stop = self._resolveFrameRange(
                            self.startIndex, self.stopIndex, frame_count
                        )
                    except (cv2.error, ValueError, TypeError, OverflowError) as exc:
                        self.releaseVideo()
                        if isinstance(exc, cv2.error):
                            raise ValueError("Unable to initialize video decoder") from exc
                        raise
                    self.startIndex, self.stopIndex = start, stop

        return self.__video

    @property
    def curFrame(self):
        return self.__curFrame

    def _frameBackground(self, width, height):
        """Reuse the background template, never the mutable output frame."""
        key = (width, height, self.topColor, self.bottomColor)
        if self._backgroundKey != key:
            image = Image.new("RGB", (width, height), self.bottomColor)
            ImageDraw.Draw(image).rectangle(
                [(0, 0), (width, height // 2)],
                outline=self.topColor, fill=self.topColor,
            )
            self._backgroundImage = image
            self._backgroundKey = key
        return self._backgroundImage.copy()

    def __grabCurFrame(self):
        # OpenCV may raise instead of returning (False, None) for damaged data.
        # Treat that case as a failed read so existing playback completion logic
        # can advance to the next element rather than aborting the display loop.
        try:
            hasFrame, frame = self.video.read()
        except cv2.error:
            hasFrame, frame = False, None
        image = None
        topX, topY, botX, botY = (0, 0, Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT)
        if hasFrame:
            try:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            except cv2.error:
                return None, (topX, topY, botX, botY)
            frame = Image.fromarray(frame)

            if any((self.cropTop, self.cropBottom, self.cropRight, self.cropLeft)):
                iw, ih = frame.size
                left = min(max(self.cropLeft, 0), iw - 1)
                top = min(max(self.cropTop, 0), ih - 1)
                right = max(left + 1, iw - max(self.cropRight, 0))
                bottom = max(top + 1, ih - max(self.cropBottom, 0))
                frame = frame.crop((left, top, right, bottom))

            w = Vars.DISPLAY_X_WIDTH
            h = Vars.DISPLAY_Y_HEIGHT
            iw, ih = frame.size
            # A fitted frame reaches at least one target dimension in one resize.
            if iw != w or ih != h:
                scaledH = ih * w // iw
                scaledW = iw * h // ih
                if scaledH <= h:
                    size = (w, max(1, scaledH))
                else:
                    size = (max(1, scaledW), h)
                if size != frame.size:
                    frame = frame.resize(size, Image.BICUBIC)
                iw, ih = frame.size

            topX, topY, botX, botY = (0, 0, w, h)
            if iw < w:
                delta = (w - iw) // 2
                topX += delta
                botX = iw + topX
            if ih < h:
                delta = (h - ih) // 2
                topY += delta
                botY = ih + topY

            image = self._frameBackground(w, h)
            image.paste(frame, (topX, topY, botX, botY))

        return image, (topX, topY, botX, botY)

    def _seekFrame(self, index):
        """Position the decoder at a frame without changing playback state."""
        self.video.set(cv2.CAP_PROP_POS_FRAMES, index)

    def convertVideoToImages(self):
        self._seekFrame(self.startIndex)
        while self.video.get(cv2.CAP_PROP_POS_FRAMES) <= self.stopIndex:
            frame = self.__grabCurFrame()
            if frame[0] is None:
                # A failed decoder read may not advance CAP_PROP_POS_FRAMES.
                # Stop rather than yielding empty frames indefinitely.
                break
            yield frame

    @property
    def firstFrame(self):
        bbox = self.__curFrameBBox
        if self.__firstFrame is None:
            saveCurIndex = self.video.get(cv2.CAP_PROP_POS_FRAMES)
            try:
                self._seekFrame(self.startIndex)
                self.__firstFrame, bbox = self.__grabCurFrame()
            finally:
                self._seekFrame(saveCurIndex)

        return self.__firstFrame, bbox

    @property
    def lastFrame(self):
        bbox = self.__curFrameBBox
        if self.__lastFrame is None:
            saveCurIndex = self.video.get(cv2.CAP_PROP_POS_FRAMES)
            try:
                self._seekFrame(self.stopIndex)
                self.__lastFrame, bbox = self.__grabCurFrame()
            finally:
                self._seekFrame(saveCurIndex)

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

    def _invalidateFrameCache(self):
        """Discard frames rendered using previous range, crop, or colors."""
        self.__firstFrame = None
        self.__curFrame = None
        self.__curFrameBBox = None
        self.__lastFrame = None

    def setRepeatCnt(self, repeat):
        self.repeat = repeat

    @staticmethod
    def _validateFrameRange(startIndex, stopIndex):
        """Reject impossible explicit ranges; retain legacy negative defaults."""
        if startIndex < -1:
            raise ValueError("startIndex must be -1 or nonnegative")
        if stopIndex < -2:
            raise ValueError("stopIndex must be -2, -1, or nonnegative")
        # A negative stop is a legacy end-of-video sentinel, resolved on load.
        if startIndex >= 0 and stopIndex >= 0 and startIndex > stopIndex:
            raise ValueError("startIndex cannot exceed stopIndex")

    @classmethod
    def _resolveFrameRange(cls, startIndex, stopIndex, frame_count):
        """Resolve legacy sentinels and reject indices outside a decoded video."""
        cls._validateFrameRange(startIndex, stopIndex)
        if frame_count <= 0:
            raise ValueError("video contains no frames")
        start = max(startIndex, 0)
        stop = frame_count - 1 if stopIndex < 0 else stopIndex
        if start >= frame_count or stop >= frame_count:
            raise ValueError(
                f"frame range {start}..{stop} exceeds video frame count {frame_count}"
            )
        cls._validateFrameRange(start, stop)
        return start, stop

    def setStartIndex(self, startIndex):
        self._validateFrameRange(startIndex, getattr(self, "stopIndex", -2))
        self.startIndex = startIndex
        self._invalidateFrameCache()

    def setStopIndex(self, stopIndex):
        self._validateFrameRange(getattr(self, "startIndex", -1), stopIndex)
        self.stopIndex = stopIndex
        self._invalidateFrameCache()

    def setCropTop(self, cropTop):
        self.cropTop = cropTop
        self._invalidateFrameCache()

    def setCropBottom(self, cropBottom):
        self.cropBottom = cropBottom
        self._invalidateFrameCache()

    def setCropLeft(self, cropLeft):
        self.cropLeft = cropLeft
        self._invalidateFrameCache()

    def setCropRight(self, cropRight):
        self.cropRight = cropRight
        self._invalidateFrameCache()

    @property
    def videoWidth(self):
        return self.video.get(cv2.CAP_PROP_FRAME_WIDTH)

    @property
    def videoHeight(self):
        return self.video.get(cv2.CAP_PROP_FRAME_HEIGHT)

    def _finishFailedTransitionFrame(self):
        """Skip an unreadable transition anchor and finish this element.

        A transition cannot render without its video anchor image.  Mark both
        transitions inactive so the playlist can advance on this render cycle.
        """
        self.__curFrame = None
        self.__curFrameBBox = None
        self.__currentRepeat = 0
        self.displayed = True
        self.transIn.reset(active=False)
        self.transOut.reset(active=False)

    def display(self, display):
        if not self.displayed:
            transVideo = None

            if self.transIn.active:
                first_image = self.firstFrame[0]
                if first_image is None:
                    self._finishFailedTransitionFrame()
                    return None
                transVideo = self.transIn.display(
                    first_image,
                    display.width,
                    display.height,
                    display.getPrevImage(),
                    self.bottomColor,
                )
            if self.transOut.active:
                last_image = self.lastFrame[0]
                if last_image is None:
                    self._finishFailedTransitionFrame()
                    return None
                transVideo = self.transOut.display(
                    last_image,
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
            last_image = self.lastFrame[0]
            if last_image is None:
                self._finishFailedTransitionFrame()
                return None
            transVideo = self.transOut.display(
                last_image,
                display.width,
                display.height,
                display.getNextImage(),
                self.bottomColor,
            )
        return transVideo

    def setButtonVideo(self, _width, height):
        # Decode once and fail clearly before allocating a Tk thumbnail.
        # An unreadable source must not cause an AttributeError on None.size.
        first_image, _bbox = self.firstFrame
        if first_image is None:
            raise ValueError("Unable to decode first video frame for button preview")
        self._setButtonPreview(self._buildMediaPreview(
            first_image, height, self.topColor, self.bottomColor))
        # Preserve the legacy reference used by callers of VideoDisplayElement.
        self.buttonVideo = self.buttonImage

    def getButton(self, parent, width, height):
        width = self._createButton(parent, width, "Duration\t= %d ms  x%d  Start = #%d  Stop = #%d  Crop=(T=#%d,B=#%d,L=#%d,R=#%d)\nTransIn\t= %s\nTransOut\t= %s\nSource\t= %s"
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
            ),)
        self.setButtonVideo(width, height)
        return self.button

    def releaseVideo(self):
        """Release the decoder without opening one or changing saved video data."""
        decoder = self.__video
        self.__video = None
        if decoder is not None:
            decoder.release()

    def setVideo(self, video):
        self.releaseVideo()
        self._invalidateFrameCache()
        self.data = video
        self.displayed = False
        self.__currentRepeat = 0

    def setForegroundColor(self, foregroundColor):
        self.setTopColor(foregroundColor)

    def setTopColor(self, topColor):
        self.topColor = colorTuple(topColor)

        self._invalidateFrameCache()

    def setBackgroundColor(self, backgroundColor):
        self.setBottomColor(backgroundColor)

    def setBottomColor(self, bottomColor):
        self.bottomColor = colorTuple(bottomColor)

        self._invalidateFrameCache()

    def _finishFailedPlaybackRead(self):
        """Finish a video after a failed decoder read instead of retrying it."""
        self.__curFrame = None
        self.__curFrameBBox = None
        self.__currentRepeat = 0
        self.displayed = True
        active = self.transOut.isNone
        self.transIn.reset(active=active)
        self.transOut.reset()

    def stepAnimationForward(self):
        if self.transIn.active:
            self.displayed = False
            self._seekFrame(self.startIndex)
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
            self._seekFrame(self.startIndex)
        elif (
            not self.displayed
            and not self.transOut.isNone
            and self.video.get(cv2.CAP_PROP_POS_FRAMES) > self.stopIndex
        ):
            self.transOut.reset()
        else:
            self.__curFrame, self.__curFrameBBox = self.__grabCurFrame()
            if self.__curFrame is None:
                self._finishFailedPlaybackRead()
                return
            if (
                self.curFrame is None
                or self.video.get(cv2.CAP_PROP_POS_FRAMES) > self.stopIndex
            ):
                self._seekFrame(self.startIndex)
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
                self._seekFrame(self.stopIndex)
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
                self._seekFrame(index)
                self.__curFrame, self.__curFrameBBox = self.__grabCurFrame()
                if self.__curFrame is None:
                    self._finishFailedPlaybackRead()
                    return

            if (
                self.curFrame is None
                or self.video.get(cv2.CAP_PROP_POS_FRAMES) > self.stopIndex
            ):
                self._seekFrame(self.startIndex)
                self.__currentRepeat += 1
                if self.__currentRepeat >= self.repeat:
                    self.displayed = True
                    self.__currentRepeat = 0
