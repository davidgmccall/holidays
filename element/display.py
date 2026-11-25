import copy
import json
from enum import Enum, auto

from PIL import Image

from color import colorTuple
from transition import transIns, transOuts
from global_vars import Vars


class PlaybackPhase(Enum):
    """Effective playback phase derived from the existing transition flags.

    This is intentionally not stored: older .hol files and the existing
    forward/backward stepping logic continue to use the original flags.
    """
    ENTERING = auto()
    SHOWING = auto()
    EXITING = auto()
    COMPLETE = auto()


class DisplayElement:
    def __init__(self, data=None, duration=1, transIn=None, transOut=None, source=None):
        self.data = data
        self.duration = duration
        self.source = source

        # Default transitions are shared templates; each element needs its own
        # copy. Explicitly supplied transitions retain their existing identity.
        self.transIn = copy.deepcopy(transIns[0]) if transIn is None else transIn
        self.transIn.reset()

        self.transOut = copy.deepcopy(transOuts[0]) if transOut is None else transOut
        self.transOut.reset(active=False)

    def _initializeColors(self, foregroundColor, backgroundColor):
        """Normalize colors without invoking runtime cache invalidation."""
        self.foregroundColor = colorTuple(foregroundColor)
        self.backgroundColor = colorTuple(backgroundColor)

    def __getstate__(self):
        """Legacy serialization hook; concrete elements supply their own state."""
        pass

    def __setstate__(self, value):
        """Legacy deserialization hook; concrete elements restore their own state."""
        pass

    def reset(self):
        self.transIn.reset()
        self.transOut.reset(active=False)

    @property
    def initiallyDisplayed(self):
        """Whether a fresh element has neither incoming nor outgoing animation."""
        return self.transIn.isNone and self.transOut.isNone

    def resetPlayback(self):
        """Reset transitions and the initial displayed flag together.

        Used by elements whose playback lifecycle is managed by DisplayElement.
        """
        DisplayElement.reset(self)
        self.displayed = self.initiallyDisplayed

    # return an Image until done and then return None
    def display(self, display):  # pylint: disable=unused-argument
        return None  # override -- return None when done

    @property
    def playbackPhase(self):
        """Resolve playback state without introducing another mutable flag."""
        # Outgoing takes precedence unless an undisplayed element is still
        # entering.  Preserve the legacy overlap behavior in which both
        # transitions can be active during a single render call.
        if self.transOut.active and (self.displayed or not self.transIn.active):
            return PlaybackPhase.EXITING
        if self.displayed:
            return PlaybackPhase.COMPLETE
        if self.transIn.active:
            return PlaybackPhase.ENTERING
        return PlaybackPhase.SHOWING

    @property
    def isPlaybackComplete(self):
        """Whether the element has finished and the playlist may advance.

        Keep this derived from playbackPhase rather than storing another flag.
        """
        return self.playbackPhase is PlaybackPhase.COMPLETE

    def _renderTransition(self, transition, display, image, other_image):
        """Render one transition with the display's shared geometry and color."""
        return transition.display(
            image, display.width, display.height,
            other_image, display.getBackgroundColor())

    def _renderOutgoingFrame(self, display, image):
        """Render an outgoing frame, preserving completion and fallback semantics."""
        frame = self._renderTransition(
            self.transOut, display, image, display.getNextImage())
        return image if frame is None and not self.displayed else frame

    def displayTransitionFrame(self, display, image):
        """Render the current phase; None signals playlist advancement.

        When both transitions are active, incoming is rendered first and
        outgoing overrides it, matching the established playback behavior.
        """
        phase = self.playbackPhase
        if phase is PlaybackPhase.COMPLETE:
            return None

        if phase is PlaybackPhase.ENTERING:
            frame = self._renderTransition(
                self.transIn, display, image, display.getPrevImage())
            if self.transOut.active:
                return self._renderOutgoingFrame(display, image)
            return image if frame is None else frame

        if phase is PlaybackPhase.EXITING:
            return self._renderOutgoingFrame(display, image)

        return image

    @staticmethod
    def _drawPreviewBorder(image, width, height, bottom_color):
        """Draw the shared two-tone preview edge without changing its geometry."""
        from PIL import ImageDraw

        draw = ImageDraw.Draw(image)
        draw.rectangle(
            (width + 1, height // 2, width + 10, height),
            fill=bottom_color,
            outline=bottom_color,
        )
        draw.line((width + 1, 0, width + 1, height), fill="#00000000", width=5)
        draw.line((width + 1, height // 2, width + 10, height // 2), fill="#00000000", width=5)

    @staticmethod
    def _previewWidth(image_size, height):
        """Scale a preview to the requested height without changing its aspect ratio."""
        image_width, image_height = image_size
        return int(height * image_width / float(image_height))

    @staticmethod
    def _resizePreview(image, width, height):
        """Return an independent preview resized to the requested dimensions."""
        return image.resize((width, height), Image.LANCZOS)

    def _buildMediaPreview(self, image, height, top_color, bottom_color):
        """Build the shared image/video thumbnail with its two-tone edge."""
        width = self._previewWidth(image.size, height)
        preview = Image.new("RGBA", (width + 10, height), colorTuple(top_color))
        self._drawPreviewBorder(preview, width, height, colorTuple(bottom_color))
        preview.paste(self._resizePreview(image, width, height))
        return preview

    def _clearPreviewReferences(self):
        """Discard transient Tk objects when constructing or restoring an element."""
        self.button = None
        self.buttonImage = None

    def _setButtonPreview(self, image):
        """Keep the Tk image alive and attach it to the element's button.

        The buttonImage reference must remain on the element: Tkinter does not
        retain the Python PhotoImage object for us.
        """
        from PIL import ImageTk

        self.buttonImage = ImageTk.PhotoImage(image)
        self.button.config(image=self.buttonImage)

    @staticmethod
    def _normalizePreviewWidth(width):
        """Normalize the width accepted by list entry and text previews."""
        if isinstance(width, str):
            width = int(width)
        return max(width, 100)

    def _createButton(self, parent, width, text):
        """Create the common list entry button and normalize its preview width."""
        from tkinter import Button, LEFT, W

        width = self._normalizePreviewWidth(width)
        self.button = Button(
            parent, anchor=W, padx=5, pady=5, compound=LEFT,
            justify=LEFT, text=text,
        )
        return width

    # sets the button image in setButton
    def setButtonImage(self, width, height):
        pass  # override

    # return a Button representation to display in listbox
    def getButton(self, parent, width, height):  # pylint: disable=unused-argument
        return "Need To Override"  # override

    def _stepIncomingForward(self):
        """Advance or finish the incoming transition."""
        self.displayed = False
        if self.transIn.atEnd:
            self.transIn.reset(active=False)
            self.transOut.reset(active=False)
        else:
            self.transIn.stepAnimationForward()

    def _stepOutgoingForward(self):
        """Advance the outgoing transition while the element is visible."""
        self.displayed = True
        if self.transOut.atEnd:
            # Transition.stepAnimationForward() wraps at steps + 1.  Finish
            # before wrapping so displayTransitionFrame() can return None.
            self.transOut.reset(Vars.NO_DIRECTION, active=False)
        else:
            self.transOut.stepAnimationForward()

    def _restartForwardCycle(self):
        """Restore transition state after the outgoing transition finishes."""
        self.transIn.reset()
        self.transOut.reset(active=self.transOut.isNone)
        self.displayed = False

    def _startOutgoingTransition(self):
        """Activate the outgoing transition after the incoming phase."""
        self.transOut.reset()

    def stepAnimationForward(self):
        """Advance one playback step without changing the legacy state machine."""
        if self.transIn.active:
            self._stepIncomingForward()
        elif self.transOut.active:
            self._stepOutgoingForward()
        elif self.transOut.atEnd:
            self._restartForwardCycle()
        elif not self.displayed and not self.transOut.isNone:
            self._startOutgoingTransition()
        else:
            self.displayed = not self.displayed
            if self.displayed:
                self.transIn.reset(active=self.transOut.isNone)
                self.transOut.reset()

    def _stepIncomingBackward(self):
        """Reverse or finish the incoming transition."""
        if self.transIn.atBegin:
            self.displayed = not self.transOut.isNone
            self.transIn.reset(Vars.BACKWARDS, active=False)
            self.transOut.reset(Vars.BACKWARDS)
        else:
            self.displayed = False
            self.transIn.stepAnimationBackward()

    def _stepOutgoingBackward(self):
        """Reverse or finish the outgoing transition."""
        if self.transOut.atBegin:
            self.transIn.reset(Vars.BACKWARDS, active=False)
            self.transOut.reset(Vars.BACKWARDS, active=False)
            self.displayed = False
        else:
            self.transOut.stepAnimationBackward()

    def _restartBackwardCycle(self):
        """Restore reverse transitions after leaving the displayed phase."""
        self.transIn.reset(Vars.BACKWARDS)
        if self.transIn.isNone:
            self.transOut.reset(Vars.BACKWARDS)
            self.displayed = self.transOut.isNone

    def stepAnimationBackward(self):
        """Reverse one playback step without changing the legacy state machine."""
        if self.transIn.active:
            self._stepIncomingBackward()
        elif self.transOut.active:
            self._stepOutgoingBackward()
        elif not self.displayed:
            self._restartBackwardCycle()
        else:
            self.displayed = not self.displayed

    # The controller dispatches these setters by name to heterogeneous elements.
    # Keep no-op defaults so elements without text or color controls can safely
    # receive the same calls. Concrete elements override only supported setters.
    def setForegroundColor(self, foregroundColor):  # pylint: disable=unused-argument
        """Optional foreground-color setter for compatible elements."""
        pass

    def setBackgroundColor(self, backgroundColor):  # pylint: disable=unused-argument
        """Optional background-color setter for compatible elements."""
        pass

    def setText(self, text):
        """Optional text setter for text-bearing elements."""
        pass

    def setAdjYText(self, y):
        """Optional vertical text-offset setter used by the display controller."""
        pass

    def setAdjHeightText(self, h):
        """Optional text-height adjustment used by the display controller."""
        pass

    def getImage(self, first=True, last=False):  # pylint: disable=unused-argument
        pass  # override

    def getDuration(self):
        if self.transIn.active:
            return self.transIn.duration
        if self.transOut.active and not self.transOut.atBegin:
            return self.transOut.duration
        return self.duration

    def setDuration(self, duration):
        self.duration = duration

    def setTransInDuration(self, duration):
        self.transIn.duration = duration

    def setTransOutDuration(self, duration):
        self.transOut.duration = duration

    def setTransInSteps(self, steps):
        self.transIn.steps = steps

    def setTransOutSteps(self, steps):
        self.transOut.steps = steps

    def setTransOutUseOther(self, useOther):
        self.transOut.useOther = useOther

    def setTransInUseOther(self, useOther):
        self.transIn.useOther = useOther

    def setTransIn(self, transIn):
        self.transIn = copy.deepcopy(transIn)

    def setTransOut(self, transOut):
        self.transOut = copy.deepcopy(transOut)

    @staticmethod
    def _transitionJson(transition, defaultName):
        """Serialize a configured transition, omitting the default placeholder."""
        return json.loads(transition.dumpJson()) if transition and transition.name != defaultName else None

    @staticmethod
    def _writeJson(file, payload):
        """Write the common UTF-8 element JSON representation."""
        file.write(json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"))

    def dumpJson(self, file):
        file.write("{}".encode("utf-8"))
