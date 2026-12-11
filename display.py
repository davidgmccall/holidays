#! /usr/bin/env python3
from playlist_json import save_playlist_atomic
# pylint: disable=no-member
import copy
import logging
import legacy_import
import undo_history
import drawing_tools
from element_editor import sync_editor
import fnmatch
import math
import os
import re
import signal
import time
from datetime import timedelta
from functools import wraps
from time_utils import calendar_date
from tkinter import (
    TclError,
    ACTIVE,
    ALL,
    BOTH,
    DISABLED,
    HORIZONTAL,
    LEFT,
    NW,
    RIGHT,
    TOP,
    YES,
    BooleanVar,
    Canvas,
    Frame,
    IntVar,
    StringVar,
    Label,
    Menu,
    PanedWindow,
    X,
    messagebox,
)
from tkinter.colorchooser import askcolor
from tkinter.filedialog import (
    askdirectory,
    askopenfile,
    askopenfilename,
    asksaveasfilename,
)

from time_utils import local_now
from weather import WeatherRefresh, fallback_sun_times
from seasonal_scheduler import maintain_season, update_animation
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageTk

from color import colorString, colorTuple, contrastColor, hsvPaletteColor
from dialog import NumberDialog, TextDialog
from dialog.font import FontDialog, font_name
from element import (
    ImageDisplayElement,
    TestDisplayElement,
    TextDisplayElement,
    UntilDisplayElement,
    VideoDisplayElement,
)
from global_vars import Vars
from list_button_box import ListButtonBox
from load_hol_json import load_hol_json
from print_exception import print_exception
from playback_completion import should_advance_playlist
from shift_image import shift_image
from transition import (
    DECORATIVE_NAMES,
    DISTORTION_NAMES,
    PIXEL_MOSAIC_NAMES,
    MOTION_NAMES,
    REVEAL_NAMES,
    Transition,
    transIns,
    transOuts,
)

PUSHOVER_APP_TOKEN=os.environ.get("PUSHOVER_APP_TOKEN", "")

def basenameNoExt(path):
    return os.path.splitext(os.path.basename(path))[0]


def _centered_image_box(image_size, target_size):
    """Center smaller dimensions while retaining the target bounds otherwise."""
    iw, ih = image_size
    width, height = target_size
    left = max(0, (width - iw) // 2)
    top = max(0, (height - ih) // 2)
    return left, top, left + min(iw, width), top + min(ih, height)


def pause(func):
    @wraps(func)
    def paused(*args, **kwargs):
        s = args[0]
        saveAnimate = s.animate
        try:
            s.setAnimation(False)
            return func(*args, **kwargs)
        finally:
            s.setAnimation(saveAnimate)

    return paused


def updateUndoMenu(func):
    @wraps(func)
    def updateUndo(*args, **kwargs):
        try:
            s = args[0]

            func(*args, **kwargs)

            if s.undoParentMenu is not None:
                s.undoParentMenu.entryconfigure(
                    1, state="normal" if s.undosIndex > 0 else "disabled"
                )
                s.undoParentMenu.entryconfigure(
                    2, state="normal" if s.undosIndex != len(s.undos) - 1 else "disabled"
                )
        except Exception:
            print_exception()

    return updateUndo


def undoable(func):
    @wraps(func)
    def saveUndo(*args, **kwargs):
        s = args[0]
        preIndex = None
        preDE = None
        if not s.inSaveUndo:
            s.inSaveUndo = True
            try:
                undoType = Vars.UNDO_CHANGE
                if func.__name__ == "move":
                    undoType = Vars.UNDO_MOVE
                    preIndex = s.displayIndex
                elif re.match("^(new|add).*", func.__name__, re.I):
                    undoType = Vars.UNDO_INSERT
                elif re.match("^delete.*", func.__name__, re.I):
                    undoType = Vars.UNDO_DELETE
                    preIndex = s.displayIndex
                    preDE = s.displayElements[s.displayIndex]

                func(*args, **kwargs)

                try:
                    index = s.displayIndex
                    if not s.cancelUndo:
                        if undoType == Vars.UNDO_MOVE:
                            s.appendUndo((preIndex, undoType, index))
                        elif undoType == Vars.UNDO_DELETE:
                            s.appendUndo((preIndex, undoType, preDE))
                        else:
                            _, _, de = undo_history.snapshot(s)
                            s.appendUndo((index, undoType, de))
                except Exception:
                    print_exception()

            finally:
                s.inSaveUndo = False
                s.cancelUndo = False
        else:
            func(*args, **kwargs)

    return saveUndo


def editable(func):
    @wraps(func)
    def isEditable(*args, **kwargs):
        s = args[0]
        if s.editMode and not s.animate:
            func(*args, **kwargs)
        elif (
            s.grabForegroundFromGrid
            or s.grabBackgroundFromGrid
            or s.grabForegroundFromPalette
            or s.grabBackgroundFromPalette
        ):
            func(*args, **kwargs)

    return isEditable


def noEditMode(func):
    @wraps(func)
    def withNoEditMode(*args, **kwargs):
        s = args[0]

        # temporarily turn off edit mode
        (editMode, s.editMode) = (s.editMode, False)

        try:
            func(*args, **kwargs)

            # need to repaint if in edit mode
            if editMode and s.displayElements[s.displayIndex].display(s) is None:
                s.displayElements[s.displayIndex].stepAnimationForward()
                s.paint()
        finally:
            s.editMode = editMode

        # need to repaint if in edit mode
        if editMode:
            s.paint()

    return withNoEditMode


class Display:
    def __init__(
        self,
        root,
        displaySize=(Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
        gridSize=(Vars.GRID_X_STEP_WIDTH, Vars.GRID_Y_STEP_HEIGHT),
        animate=False,
        fullscreen=False,
        autoSunSetRise=True,
        seasons=None,
        syncer=None,
    ):
        self._initPlaylistState(displaySize, gridSize)
        self._initMenuReferences()
        self._initEditorVariables()
        self._initPlaybackState(animate, fullscreen, autoSunSetRise, seasons, syncer)
        self._initEditingState()
        self._initRoot(root)
        self._initDrawingState()
        self._buildWorkspace(root)
        self._buildFileMenu()
        self._buildEditMenu()
        self._buildElementMenus()
        self._buildOtherMenus()
        self._configureWindowMode(root)
        self._installSignalHandlers()

    def _initPlaylistState(self, displaySize, gridSize):
        self.displayElements = [TestDisplayElement()]
        self.listbox = None
        self.canvas = None
        self.undos = []
        self.undosIndex = -1

        (self.width, self.height) = displaySize
        (self.numPixelsX, self.numPixelsY) = gridSize
        self.minDuration = 1  # int(math.ceil(self.numLights*24*0.00125+0.05))
        self.inSaveUndo = False
        self.cancelUndo = False
        self.file = None
        self.lastFileOpened = None
        self.lastImport = None
        self.lastImageFileName = None
        self.lastVideoFileName = None
        self.lastExportDirName = None
        self.displayIndex = 0
        self.job = None
        self.image = None
        self.photoImage = None
        self.copyImage = None

    def _initMenuReferences(self):
        self.openParentMenu = None
        self.mergeParentMenu = None
        self.importParentMenu = None
        self.exportImagesParentMenu = None
        self.saveParentMenu = None
        self.saveAsParentMenu = None
        self.undoParentMenu = None
        self.redoParentMenu = None
        self.cutParentMenu = None
        self.copyParentMenu = None
        self.pasteParentMenu = None
        self.clearSelectionParentMenu = None
        self.selectAllParentMenu = None
        self.newTextParentMenu = None
        self.newUntilParentMenu = None
        self.newImageParentMenu = None
        self.newVideoParentMenu = None
        self.addTextParentMenu = None
        self.addUntilParentMenu = None
        self.addImageParentMenu = None
        self.deleteParentMenu = None
        self.moveUpParentMenu = None
        self.moveDownParentMenu = None
        self.transitionMenu = None
        self.transInMenu = None
        self.transOutMenu = None
        self.imageMenu = None
        self.videoMenu = None
        self.colorMenu = None
        self.animationMenu = None
        self.antiAliasParentMenu = None
        self.adjYTextParentMenu = None
        self.adjHeightTextParentMenu = None
        self.setTextParentMenu = None
        self.setUntilParentMenu = None
        self.setUntilMenuIndex = None
        self.setUntilNameMenuIndex = None

    def _initEditorVariables(self):
        self.wordsPerLine = BooleanVar()
        self.wordsPerLine.set(False)
        self.fontAntiAliasing = BooleanVar()
        self.fontAntiAliasing.set(False)
        self.showXY = BooleanVar()
        self.showXY.set(False)
        self.showLEDIndex = BooleanVar()
        self.showLEDIndex.set(False)
        self.toolIndex = IntVar()
        self.toolIndex.set(0)
        self.fontIndex = IntVar()
        self.fontIndex.set(0)
        self.startIndex = IntVar()
        self.startIndex.set(0)
        self.stopIndex = IntVar()
        self.stopIndex.set(0)
        self.maxIndex = IntVar()
        self.maxIndex.set(0)
        self.repeatCnt = IntVar()
        self.repeatCnt.set(0)
        self.cropTop = IntVar()
        self.cropTop.set(0)
        self.cropBottom = IntVar()
        self.cropBottom.set(0)
        self.cropLeft = IntVar()
        self.cropLeft.set(0)
        self.cropRight = IntVar()
        self.cropRight.set(0)
        self.cropWidth = IntVar()
        self.cropWidth.set(0)
        self.cropHeight = IntVar()
        self.cropHeight.set(0)
        self.transInSave = None
        self.transInName = StringVar(value="No In")
        self.transInUseOther = BooleanVar()
        self.transInUseOther.set(False)
        self.transOutSave = None
        self.transOutName = StringVar(value="No Out")
        self.transOutUseOther = BooleanVar()
        self.transOutUseOther.set(False)

    def _initPlaybackState(self, animate, fullscreen, autoSunSetRise, seasons, syncer):
        self.duration = 1  # milliseconds
        self.transInDuration = 1  # milliseconds
        self.transOutDuration = 1  # milliseconds
        self.transInSteps = self.numPixelsX
        self.transOutSteps = self.numPixelsX
        self.animate = animate
        self.fullscreen = fullscreen
        self.autoSunSetRise = autoSunSetRise
        self.lastSunSetRiseGet = None
        self.sunriseHour = 6
        self.sunriseMinute = 0
        self.sunsetHour = 18
        self.sunsetMinute = 0
        self._sun_source = "emergency defaults"
        self.debugSunSetRise = local_now() - timedelta(minutes=1)
        self._refreshLocalSunTimes(local_now())

        self.seasons = seasons
        self.syncer = syncer

    def _initEditingState(self):
        self.editMode = False
        Vars.EDITMODE = self.editMode
        self.setForegroundColor("#FFFFFF")
        self.setBackgroundColor("#000000")
        self.grabForegroundFromGrid = False
        self.grabBackgroundFromGrid = False
        self.grabForegroundFromPalette = False
        self.grabBackgroundFromPalette = False
        self.setFontText("")
        self.setAdjYText(0)
        self.setAdjHeightText(0)
        self.selectionOn = False
        (
            self.startSelectionX,
            self.startSelectionY,
            self.endSelectionX,
            self.endSelectionY,
        ) = (0, 0, 0, 0)

    def _initRoot(self, root):
        self.root = root
        self.root.title("Holiday Display")

        self.blankMenu = Menu(root)
        self.menu = Menu(root)

    def _initDrawingState(self):
        self.startGridX = None
        self.endGridX = None
        self.startGridY = None
        self.endGridY = None

        self.saveImage = None

        self.fontText = ""

        self.grabFromPaletteHValue = None
        self.grabFromPaletteSRange = None
        self.grabFromPaletteVRange = None

    def _buildWorkspace(self, root):
        pw = PanedWindow(root, orient=HORIZONTAL, background="black", bd=0, sashwidth=0)
        pw.pack(fill=BOTH, expand=YES)

        self.editFrame = Frame(
            pw,
            background="black",
            highlightbackground="black",
            highlightcolor="black",
            highlightthickness=0,
        )
        self.editFrame.pack(side=LEFT, fill=BOTH, expand=YES)

        self.canvas = Canvas(
            self.editFrame,
            width=self.width,
            height=self.height,
            background=colorString(self.backgroundColor),
        )
        self.canvas.pack(side=TOP, fill=BOTH, expand=YES)
        self.canvas.bind("<Button 1>", self.mouseClick)
        self.canvas.bind("<B1-Motion>", self.mouseDragged)
        self.canvas.bind("<ButtonRelease 1>", self.mouseReleased)
        pw.add(self.editFrame, stretch="always")

        frame = Frame(root)
        self.videoProgress = Label(frame, anchor="e", relief="raised", bd=1)
        self.workspace = pw
        self.listbox = ListButtonBox(frame, width=self.width, height=self.height)
        frame.pack(side=RIGHT, fill=BOTH, expand=YES)
        pw.add(frame, stretch="always")

        i = 0
        self.setDisplayElement(i)

        self.updateListBox()

        self.canvas.bind("<Configure>", self.resize)

        self.clearUndos()

    def _buildFileMenu(self):
        filemenu = Menu(self.menu)
        self.menu.add_cascade(label="File", menu=filemenu)
        self.addOpenMenu(filemenu)
        self.addMergeMenu(filemenu)
        self.addImportMenu(filemenu)
        self.addExportImagesMenu(filemenu)
        filemenu.add_separator()
        self.addSaveMenu(filemenu)
        self.addSaveAsMenu(filemenu)
        filemenu.add_separator()
        filemenu.add_command(label="Exit", command=self.quit, accelerator="CTRL-Q")

    def _buildEditMenu(self):
        editmenu = Menu(self.menu)
        self.menu.add_cascade(label="Edit", menu=editmenu)
        self.addUndoMenu(editmenu)
        self.addRedoMenu(editmenu)
        self.addCutMenu(editmenu)
        self.addCopyMenu(editmenu)
        self.addPasteMenu(editmenu)
        self.addClearSelectionMenu(editmenu)
        self.addSelectAllMenu(editmenu)
        editmenu.add_separator()
        self.addNewTextMenu(editmenu)
        self.addAddTextMenu(editmenu)
        editmenu.add_separator()
        self.addNewUntilMenu(editmenu)
        self.addAddUntilMenu(editmenu)
        editmenu.add_separator()
        self.addNewImageMenu(editmenu)
        self.addAddImageMenu(editmenu)
        editmenu.add_separator()
        self.addNewVideoMenu(editmenu)
        editmenu.add_separator()
        self.addDeleteMenu(editmenu)
        editmenu.add_separator()
        self.addMoveUpMenu(editmenu)
        self.addMoveDownMenu(editmenu)

    def _buildElementMenus(self):
        textmenu = Menu(self.menu)
        self.addSetTextMenu(textmenu)
        textmenu.add_checkbutton(
            label="One Word Per Line (Drop Letters)",
            variable=self.wordsPerLine,
            command=lambda: self.callDisplayElementFunc("setWordsPerLine", self.wordsPerLine.get()),
        )
        self.addAntiAliasingMenu(textmenu)
        self.discoverFonts()
        self.addFontChooser(textmenu, TextDisplayElement)
        self.addAdjYTextMenu(textmenu)
        self.addAdjHeightTextMenu(textmenu)
        textmenu.add_command(label="Drop Animation Speed...", command=self.queryTextAnimationSpeed)
        self.textAnimationSpeedMenu = textmenu
        self.textAnimationSpeedIndex = textmenu.index("end")
        textmenu.configure(postcommand=self.updateTextMenuLabels)

        untilmenu = Menu(self.menu)
        self.addSetUntilMenu(untilmenu)
        self.addAntiAliasingMenu(untilmenu)
        self.addFontChooser(untilmenu, UntilDisplayElement)
        untilmenu.configure(postcommand=self.updateFontChooserMenus)
        self.addAdjYTextMenu(untilmenu)
        self.addAdjHeightTextMenu(untilmenu)

        self.menu.add_cascade(label="Text", menu=textmenu)
        self.menu.add_cascade(label="Image", menu=self.getImageMenu(self.menu))
        self.menu.add_cascade(label="Video", menu=self.getVideoMenu(self.menu))
        self.menu.add_cascade(label="Until", menu=untilmenu)

        self.menu.entryconfigure(3, state="disabled")
        self.menu.entryconfigure(4, state="disabled")
        self.menu.entryconfigure(5, state="disabled")
        self.menu.entryconfigure(6, state="disabled")

    def _buildOtherMenus(self):
        self.menu.add_cascade(label="Color", menu=self.getColorMenu(self.menu))

        self.menu.add_cascade(label="Animation", menu=self.getAnimationMenu(self.menu))

        self.menu.add_cascade(
            label="Transitions", menu=self.getTransitionsMenu(self.menu)
        )

        helpmenu = Menu(self.menu)
        self.menu.add_cascade(label="Help", menu=helpmenu)
        helpmenu.add_command(label="About...", command=About)
        helpmenu.add_separator()
        helpmenu.add_checkbutton(
            label="Show X,Y", variable=self.showXY, onvalue=True, offvalue=False
        )
        helpmenu.add_checkbutton(
            label="Show LED Index",
            variable=self.showLEDIndex,
            onvalue=True,
            offvalue=False,
        )

    def _configureWindowMode(self, root):
        if self.fullscreen:
            self.menuShown = False
            root.config(menu=self.blankMenu)
            self.root.config(cursor="none")
        else:
            self.menuShown = True
            root.config(menu=self.menu)
            self.root.config(cursor="")
        self._updateVideoProgress()

    def _installSignalHandlers(self):
        # Signal handlers must not call Tk APIs. Tk cleanup runs on its event loop.
        self._shutdown_requested = False
        self._shutdown_check_job = self.root.after(100, self._checkShutdown)
        signal.signal(signal.SIGTERM, self._requestShutdown)
        signal.signal(signal.SIGINT, self._requestShutdown)
        signal.signal(signal.SIGQUIT, self._requestShutdown)
        signal.signal(signal.SIGUSR1, self.signalAnimateToggle)
        signal.signal(signal.SIGUSR2, self.signalAnimateToggle)

    def signalAnimateToggle(self, signum=0, frame=None):  # pylint: disable=unused-argument
        self.toggleAnimation()

    def _requestShutdown(self, signum, frame):  # pylint: disable=unused-argument
        # Only set a flag inside the signal handler; do not call Tkinter here.
        self._shutdown_requested = True

    def _checkShutdown(self):
        self._shutdown_check_job = None
        if self._shutdown_requested:
            self.quit()
        elif not getattr(self, "_shutting_down", False):
            self._shutdown_check_job = self.root.after(100, self._checkShutdown)

    def quit(self, signum=0, frame=None):  # pylint: disable=unused-argument
        # Stop recurring work before leaving the Tk event loop.
        if getattr(self, "_shutting_down", False):
            return
        self._shutting_down = True
        try:
            for attribute in ("_shutdown_check_job", "job"):
                job = getattr(self, attribute, None)
                if job is not None:
                    setattr(self, attribute, None)
                    try:
                        self.root.after_cancel(job)
                    except TclError:
                        logging.warning("Unable to cancel shutdown callback %s", attribute)
            try:
                if self.syncer:
                    self.syncer.stop()
            finally:
                self._releasePlaylistVideos(getattr(self, "displayElements", ()))
        finally:
            self.root.quit()

    def fullscreenClick(self, event):  # pylint: disable=unused-argument
        if not self.editMode:
            if self.menuShown:
                self.menuShown = False
                self.root.config(menu=self.blankMenu)
                self.root.config(cursor="none")
            else:
                self.menuShown = True
                self.root.config(menu=self.menu)
                self.root.config(cursor="")
            self._updateVideoProgress()

    def mouseToGrid(self, event):
        return (int(event.x), int(event.y))

    def commonTools(self, event, done=False):  # pylint: disable=unused-argument
        if self.toolIndex.get() == Vars.TOOL_LINE:
            self.toolLine(
                self.startGridX,
                self.startGridY,
                self.endGridX,
                self.endGridY,
                done=done,
            )
        elif self.toolIndex.get() == Vars.TOOL_BOX:
            self.toolBox(
                self.startGridX,
                self.startGridY,
                self.endGridX,
                self.endGridY,
                filled=False,
                done=done,
            )
        elif self.toolIndex.get() == Vars.TOOL_FILLED_BOX:
            self.toolBox(
                self.startGridX,
                self.startGridY,
                self.endGridX,
                self.endGridY,
                filled=True,
                done=done,
            )
        elif self.toolIndex.get() == Vars.TOOL_CIRCLE:
            self.toolCircle(
                self.startGridX,
                self.startGridY,
                self.endGridX,
                self.endGridY,
                filled=False,
                done=done,
            )
        elif self.toolIndex.get() == Vars.TOOL_FILLED_CIRCLE:
            self.toolCircle(
                self.startGridX,
                self.startGridY,
                self.endGridX,
                self.endGridY,
                filled=True,
                done=done,
            )
        elif self.toolIndex.get() == Vars.TOOL_SELECTION:
            self.cancelUndo = True
            self.selectionOn = True
            (
                self.startSelectionX,
                self.startSelectionY,
                self.endSelectionX,
                self.endSelectionY,
            ) = (self.startGridX, self.startGridY, self.endGridX, self.endGridY)
            self.toolSelection(
                self.startSelectionX,
                self.startSelectionY,
                self.endSelectionX,
                self.endSelectionY,
                done=done,
            )

    @editable
    def mouseClick(self, event=None):
        self.selectionOn = False
        (self.startGridX, self.startGridY) = self.mouseToGrid(event)
        (self.endGridX, self.endGridY) = (self.startGridX, self.startGridY)
        if self.grabForegroundFromGrid:
            self.foregroundFromGrid()
        elif self.grabBackgroundFromGrid:
            self.backgroundFromGrid()
        elif self.grabForegroundFromPalette:
            self.foregroundFromPalette()
        elif self.grabBackgroundFromPalette:
            self.backgroundFromPalette()
        elif self.toolIndex.get() == Vars.TOOL_POINT:
            self.toolPoint(self.startGridX, self.startGridY, self.getForegroundColor())
        elif self.toolIndex.get() == Vars.TOOL_ERASE:
            self.toolPoint(self.startGridX, self.startGridY, self.getBackgroundColor())
        elif self.toolIndex.get() == Vars.TOOL_BRIGHTEN_PIXEL:
            self.toolAdjustPoint(self.startGridX, self.startGridY, 1.1)
        elif self.toolIndex.get() == Vars.TOOL_DARKEN_PIXEL:
            self.toolAdjustPoint(self.startGridX, self.startGridY, 0.9)
        else:
            self.saveImage = self.image.copy()
            self.saveImage.load()
            self.commonTools(event, done=False)

    @editable
    @undoable
    def mouseReleased(self, event=None):
        if (
            not self.grabForegroundFromGrid
            and not self.grabBackgroundFromGrid
            and not self.grabForegroundFromPalette
            and not self.grabBackgroundFromPalette
        ):
            self.selectionOn = False
            (self.endGridX, self.endGridY) = self.mouseToGrid(event)
            if self.toolIndex.get() == Vars.TOOL_FILL:
                self.toolFill(self.endGridX, self.endGridY)
            else:
                self.commonTools(event, done=True)
                self.saveImage = None

    @editable
    def mouseDragged(self, event=None):
        if (
            not self.grabForegroundFromGrid
            and not self.grabBackgroundFromGrid
            and not self.grabForegroundFromPalette
            and not self.grabBackgroundFromPalette
        ):
            self.selectionOn = False
            (gridX, gridY) = self.mouseToGrid(event)
            if (gridX, gridY) != (self.endGridX, self.endGridY):
                (self.endGridX, self.endGridY) = (gridX, gridY)
                if self.toolIndex.get() == Vars.TOOL_POINT:
                    self.toolPoint(
                        self.endGridX, self.endGridY, self.getForegroundColor()
                    )
                elif self.toolIndex.get() == Vars.TOOL_ERASE:
                    self.toolPoint(
                        self.endGridX, self.endGridY, self.getBackgroundColor()
                    )
                elif self.toolIndex.get() == Vars.TOOL_BRIGHTEN_PIXEL:
                    self.toolAdjustPoint(self.endGridX, self.endGridY, 1.1)
                elif self.toolIndex.get() == Vars.TOOL_DARKEN_PIXEL:
                    self.toolAdjustPoint(self.endGridX, self.endGridY, 0.9)
                else:
                    self.commonTools(event, done=False)

    def applyToCurrentDisplayElement(self, func, assignToData=False, done=True):
        if assignToData:
            self.image = func(self.image)
        else:
            func(self.image)

        de = self.displayElements[self.displayIndex]
        if done and isinstance(de, ImageDisplayElement):
            if assignToData:
                de.data = func(de.data)
            else:
                func(de.data)
            de.setButtonImage(self.canvas["width"], 48)
        self.paint()

    def toolPoint(self, x, y, color):
        self.applyToCurrentDisplayElement(lambda data: drawing_tools.point(data, x, y, color))

    def toolAdjustPoint(self, x, y, adj):
        self.applyToCurrentDisplayElement(lambda data: drawing_tools.adjust_point(data, x, y, adj))

    def toolSelection(self, x1, y1, x2, y2, done=False):  # pylint: disable=unused-argument
        self.applyToCurrentDisplayElement(lambda data: None)

    def _previewShape(self, operation, done):
        self.image = self.saveImage.copy()
        self.image.load()
        self.applyToCurrentDisplayElement(operation, done=done)

    def toolLine(self, x1, y1, x2, y2, done=False):
        if self.saveImage:
            self._previewShape(lambda data: drawing_tools.line(
                data, (x1, y1, x2, y2), self.getForegroundColor()), done)

    def toolBox(self, x1, y1, x2, y2, filled=False, done=False):
        self._previewShape(lambda data: drawing_tools.box(
            data, (x1, y1, x2, y2), self.getForegroundColor(),
            self.getBackgroundColor() if filled else None), done)

    def toolCircle(self, x1, y1, x2, y2, filled=False, done=False):
        self._previewShape(lambda data: drawing_tools.circle(
            data, (x1, y1, x2, y2), self.getForegroundColor(),
            self.getBackgroundColor() if filled else None), done)

    def fill(self, image, x, y):
        drawing_tools.fill(image, x, y, self.getForegroundColor())

    def toolFill(self, x, y):
        self.applyToCurrentDisplayElement(lambda data: self.fill(data, x, y))

    @editable
    @undoable
    def shift_image(self, x, y):
        self.applyToCurrentDisplayElement(
            lambda data: shift_image(data, x, y), assignToData=True
        )

    @editable
    def queryRotation(self):
        dialog = NumberDialog(
            self.root, 0, title="Rotation Angle", label="Degrees:", from_=-180, to=180
        )
        if dialog.value is not None:
            self.rotateImage(-dialog.value)

    @editable
    @undoable
    def rotateImage(self, degrees):
        def func(data):
            rotated = data.copy()
            blank = data.copy()
            draw = ImageDraw.Draw(blank)
            (width, height) = (self.numPixelsX, self.numPixelsY)
            draw.rectangle(
                [(0, 0), (width, height)],
                outline=self.getBackgroundColor(),
                fill=self.getBackgroundColor(),
            )
            rotated = rotated.rotate(degrees)
            iw, ih = rotated.size
            rotated = rotated.crop((0, 0, min(iw, width), min(ih, height)))
            iw, ih = rotated.size
            if iw != 0 and ih != 0:
                bb = _centered_image_box(rotated.size, (width, height))
                blank.paste(rotated, bb)
            return blank

        self.applyToCurrentDisplayElement(func, assignToData=True)

    @editable
    @undoable
    def flipImageVertically(self):
        self.applyToCurrentDisplayElement(ImageOps.flip, assignToData=True)

    @editable
    @undoable
    def flipImageHorizontally(self):
        self.applyToCurrentDisplayElement(ImageOps.mirror, assignToData=True)

    @editable
    @undoable
    def adjustImageColor(self, adj):
        self.applyToCurrentDisplayElement(
            lambda data: data.point(lambda p: p * adj), assignToData=True
        )

    @editable
    @undoable
    def sharpenImage(self):
        self.applyToCurrentDisplayElement(
            lambda data: data.filter(ImageFilter.SHARPEN), assignToData=True
        )

    @editable
    @undoable
    def smoothImage(self):
        self.applyToCurrentDisplayElement(
            lambda data: data.filter(ImageFilter.SMOOTH), assignToData=True
        )

    @editable
    @undoable
    def clearImage(self):
        self.applyToCurrentDisplayElement(
            lambda data, color=self.getBackgroundColor(), width=self.numPixelsX, height=self.numPixelsY: (
                ImageDraw.Draw(data).rectangle(
                    [(0, 0), (self.numPixelsX, self.numPixelsY)],
                    outline=color,
                    fill=color,
                )
            ),
            assignToData=False,
        )

    def resize(self, event=None):  # pylint: disable=unused-argument
        for displayElement in self.displayElements:
            displayElement.setButtonImage(int(self.canvas.winfo_width()), 48)
        if not self.animate:
            self.paint()

    def redraw(self, force=False):
        if not force:
            self.displayElements[self.displayIndex].stepAnimationForward()
        self.paint(force)

    def paint(self, force=False):
        if self.canvas:
            displayElement = self.displayElements[self.displayIndex]

            # do not redraw image if not animating and in edit mode
            if force or not self.editMode or self.animate:
                if not self.syncer or not self.syncer.syncing():
                    if (
                        self.autoSunSetRise
                        and self.seasons
                        and not self.animate
                        and not self.editMode
                    ):
                        self.image = Image.new(
                            "RGB", (self.width, self.height), "#000000"
                        )
                    else:
                        # go through each display element
                        self.image = displayElement.display(self)

                if should_advance_playlist(displayElement, self.image):
                    if self.animate:
                        if self.syncer and not self.syncer.syncing():
                            self.syncer.sync()

                        if not self.syncer or self.syncer.synced():
                            self.displayIndex = (self.displayIndex + 1) % len(
                                self.displayElements
                            )
                            displayElement = self.displayElements[self.displayIndex]
                            displayElement.stepAnimationForward()
                            self.image = displayElement.display(self)
                    else:
                        self.image = displayElement.getImage()
                        if self.image.size != (self.width, self.height):
                            self.image = self.image.resize(
                                (self.width, self.height),
                                Image.NEAREST,  # pylint: disable=no-member
                            )

                    self.listbox.scroll_to(self.displayIndex)

            self._updateVideoProgress(displayElement)

            if self.image is not None:
                if self.duration != displayElement.getDuration():
                    self.duration = displayElement.getDuration()
                self._paintCanvasImage()

    def _updateVideoProgress(self, element=None):
        """Show live frame progress without reconfiguring the menu bar."""
        label = getattr(self, "videoProgress", None)
        if label is None:
            return
        if not getattr(self, "menuShown", False):
            if label.winfo_manager():
                label.place_forget()
            return
        if element is None:
            element = self.displayElements[self.displayIndex]
        if not isinstance(element, VideoDisplayElement):
            if label.winfo_manager():
                label.place_forget()
            return
        text = (f"Video ({element.currentRepeat + 1}: "
                f"{int(max(0, element.curIndex - element.startIndex))} "
                f"of {element.stopIndex - element.startIndex})")
        if label.cget("text") != text:
            label.configure(text=text)
        if not label.winfo_manager():
            label.place(in_=self.listbox.canv, relx=1.0, x=-4, y=4, anchor="ne")
            label.lift()

    def _paintCanvasImage(self):
        """Reuse the Tk pixel buffer for opaque frames of the same size."""
        photo = getattr(self, "photoImage", None)
        if (photo is not None and self.image.mode == "RGB"
                and getattr(self, "_photoImageMode", None) == "RGB"
                and (photo.width(), photo.height()) == self.image.size):
            photo.paste(self.image)
        else:
            self.photoImage = ImageTk.PhotoImage(self.image)
            self._photoImageMode = self.image.mode
        # Keep clearing overlays (including the color palette) as before.
        self.canvas.delete(ALL)
        self.canvas.create_image(0, 0, anchor=NW, image=self.photoImage)

    def poll(self):
        if getattr(self, "_shutting_down", False):
            return
        if self.job is not None:
            self.root.after_cancel(self.job)
            self.job = None

        if self.animate:
            self.redraw()
            self.job = self.root.after(
                max(self.duration + 1, self.minDuration), self.poll
            )

        elif self.autoSunSetRise:
            self.job = self.root.after(15000, self.poll)

        local_time = local_now()
        if self.seasons is not None:
            maintain_season(self, local_time, PUSHOVER_APP_TOKEN)

        if self.debugSunSetRise <= local_time:
            self.debugSunSetRise = local_time + timedelta(hours=6)

        now = time.monotonic()
        if not hasattr(self, "_weather_refresh"):
            self._weather_refresh = WeatherRefresh()
        offset = local_time.utcoffset()
        day = local_time.date()
        if getattr(self, "_weather_day", day) != day:
            self.lastSunSetRiseGet = None
        self._weather_day = day
        if getattr(self, '_weather_local_offset', offset) != offset:
            self.lastSunSetRiseGet = None
        self._weather_local_offset = offset
        if self.lastSunSetRiseGet is None:
            self._refreshLocalSunTimes(local_time)
        sun_times = self._weather_refresh.poll(now, self.lastSunSetRiseGet)
        if sun_times is not None:
            sunrise, sunset = sun_times
            self.sunriseHour, self.sunriseMinute = sunrise.hour, sunrise.minute
            self.sunsetHour, self.sunsetMinute = sunset.hour, sunset.minute
            self.lastSunSetRiseGet = now
            self._reportSunTimes("OpenWeather")

        update_animation(self, local_time, PUSHOVER_APP_TOKEN)
        if self.autoSunSetRise:
            state = (self.animate, self.sunriseHour, self.sunriseMinute, self.sunsetHour, self.sunsetMinute)
            if getattr(self, "_reported_auto_state", None) != state:
                self._reported_auto_state = state
                print(f"Auto animation: {'ON' if self.animate else 'OFF'}; "
                      f"next automatic {'stop' if self.animate else 'start'}: "
                      f"{(self.sunriseHour if self.animate else self.sunsetHour):02d}:"
                      f"{(self.sunriseMinute if self.animate else self.sunsetMinute):02d}", flush=True)

    def _refreshLocalSunTimes(self, local_time):
        key = (local_time.date(), local_time.utcoffset())
        if getattr(self, '_astral_key', None) == key:
            return
        self._astral_key = key
        result = fallback_sun_times(local_time)
        if result is not None:
            sunrise, sunset = result
            self.sunriseHour, self.sunriseMinute = sunrise.hour, sunrise.minute
            self.sunsetHour, self.sunsetMinute = sunset.hour, sunset.minute
            self._reportSunTimes("Astral")
        else:
            self._reportSunTimes(getattr(self, "_sun_source", "retained values"), retained=True)

    def _reportSunTimes(self, source, retained=False):
        self._sun_source = source
        print(f"Sunrise/Sunset: {source}{' (retained)' if retained else ''}; "
              f"Sunrise={self.sunriseHour:02d}:{self.sunriseMinute:02d} "
              f"Sunset={self.sunsetHour:02d}:{self.sunsetMinute:02d}", flush=True)

    @updateUndoMenu
    def clearUndos(self):
        undo_history.clear(self)

    @updateUndoMenu
    def appendUndo(self, undo):
        undo_history.append(self, undo)

    @pause
    @updateUndoMenu
    def undo(self):
        undo_history.undo(self)

    def __do(self, do_type="UNDO"):
        undo_history.apply(self, do_type)

    @pause
    @updateUndoMenu
    def redo(self):
        undo_history.redo(self)

    @staticmethod
    def _releasePlaylistVideos(elements):
        for element in elements:
            if isinstance(element, VideoDisplayElement):
                element.releaseVideo()

    def openFile(self, fileToOpen, replaceOrMerge=Vars.REPLACE, holActual=None):
        if isinstance(fileToOpen, str):
            if os.path.exists(fileToOpen):
                fileToOpen = open(fileToOpen, "rb")  # pylint: disable=consider-using-with
            else:
                self.lastFileOpened = fileToOpen
                fileToOpen = None
        if fileToOpen is not None:
            try:
                displayElements = load_hol_json(fileToOpen, holActual=holActual)
                # Prepare incoming elements before changing the active playlist.
                try:
                    for de in displayElements:
                        de.reset()
                    if replaceOrMerge != Vars.REPLACE:
                        for de in self.displayElements:
                            de.reset()
                except Exception:
                    self._releasePlaylistVideos(displayElements)
                    raise
                if replaceOrMerge == Vars.REPLACE:
                    self._releasePlaylistVideos(self.displayElements)
                    self.displayElements = displayElements
                else:
                    self.displayElements.extend(displayElements)

                self.setDisplayElement(0)
                if replaceOrMerge == Vars.REPLACE:
                    self.file = fileToOpen.name
                self.clearUndos()
                self.lastFileOpened = fileToOpen.name
            finally:
                fileToOpen.close()

    def open(self, replaceOrMerge=Vars.REPLACE):
        options = {}
        options["mode"] = "rb"
        options["defaultextension"] = ".hol"
        options["filetypes"] = [("holiday files", ".hol"), ("all files", ".*")]
        if self.file is not None:
            options["initialfile"] = os.path.basename(self.file)
            options["initialdir"] = os.path.dirname(self.file)

        if replaceOrMerge == Vars.MERGE:
            options["title"] = "Merge"

        fileToOpen = askopenfile(**options)
        self.openFile(fileToOpen, replaceOrMerge)

    def _registerMenuCommand(self, menu, parentAttribute, options):
        """Register a command once, evaluating its options only on registration."""
        if getattr(self, parentAttribute) is None:
            setattr(self, parentAttribute, menu)
            menu.add_command(**options())

    def addOpenMenu(self, menu):
        self._registerMenuCommand(
            menu, 'openParentMenu',
            lambda: dict(
                label='Open',
                command=lambda: self.open(replaceOrMerge=Vars.REPLACE),
                accelerator='CTRL-O',
            ),
        )

    def addMergeMenu(self, menu):
        self._registerMenuCommand(
            menu, 'mergeParentMenu',
            lambda: dict(
                label='Merge',
                command=lambda: self.open(replaceOrMerge=Vars.MERGE),
                accelerator='CTRL-M',
            ),
        )

    def importFile(self):
        options = {}
        options["defaultextension"] = ".txt"
        options["filetypes"] = [("old led text files", ".txt"), ("all files", ".*")]
        if self.lastImport is not None:
            options["initialfile"] = os.path.basename(self.lastImport.name)
            options["initialdir"] = os.path.dirname(self.lastImport.name)

        importToOpen = askopenfile(**options)
        if importToOpen is not None:
            self.lastImport = importToOpen
            try:
                for fields in legacy_import.records(importToOpen):
                    kind = fields[0].lower()
                    if kind in ("txt", "until"):
                        properties = legacy_import.text_properties(fields)
                        element_type = TextDisplayElement if kind == "txt" else UntilDisplayElement
                        data = fields[4] if kind == "txt" else legacy_import.countdown_date(fields[4])
                        self.displayElements.append(element_type(
                            data=data,
                            **properties,
                            antiAliasing=self.fontAntiAliasing.get(),
                            fontPath=Vars.fonts[self.fontIndex.get()],
                            transIn=copy.deepcopy(transIns[0]),
                            transOut=copy.deepcopy(transOuts[0]),
                        ))
                        self.removeTest()
                        self.setDisplayElement(len(self.displayElements) - 1)
                    elif kind == "snow" or re.match(r"^\s*\d+\s*$", fields[0]):
                        try:
                            filename = fields[3] if kind == "snow" else fields[1]
                            image = legacy_import.prepare_image(
                                filename, importToOpen.name,
                                (self.width, self.height), self.image.size,
                            )
                            self.displayElements.append(ImageDisplayElement(
                                data=image.copy(),
                                duration=int(fields[2] if kind == "snow" else fields[0]),
                                foregroundColor="#FFFFFF",
                                backgroundColor="#000000",
                                transIn=copy.deepcopy(transIns[0]),
                                transOut=copy.deepcopy(transOuts[0]),
                            ))
                            self.removeTest()
                            self.setDisplayElement(len(self.displayElements) - 1)
                        except Exception as exc:
                            print_exception()
                            messagebox.showerror(
                                "Error", "Problem Loading Image\n" + str(exc),
                            )
                self.setDisplayElement(0)
            finally:
                importToOpen.close()

    def addImportMenu(self, menu):
        self._registerMenuCommand(
            menu, 'importParentMenu',
            lambda: dict(
                label='Import',
                command=self.importFile,
                accelerator='CTRL-I',
            ),
        )

    @pause
    def exportImages(self):
        options = {}
        options["title"] = "Export Image Directory"
        options["mustexist"] = True
        if self.lastExportDirName is not None:
            options["initialdir"] = self.lastExportDirName

        exportDirName = askdirectory(**options)
        if exportDirName is not None and exportDirName != "":
            self.lastExportDirName = exportDirName
            for idx, displayElement in enumerate(self.displayElements):
                if isinstance(displayElement, ImageDisplayElement):
                    fn = "%s/%s.%d.png" % (
                        exportDirName,
                        basenameNoExt(self.file),
                        idx + 1,
                    )
                    # Preserve the historical a-z/A-Z names, then use numbers.
                    suffix_index = 0
                    suffixes = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
                    while os.path.exists(fn):
                        suffix = (suffixes[suffix_index] if suffix_index < len(suffixes)
                                  else "-" + str(suffix_index - len(suffixes) + 1))
                        fn = "%s/%s.%d%s.png" % (
                            exportDirName,
                            basenameNoExt(self.file),
                            idx + 1,
                            suffix,
                        )
                        suffix_index += 1
                    displayElement.getImage().save(fn)

    def addExportImagesMenu(self, menu):
        self._registerMenuCommand(
            menu, 'exportImagesParentMenu',
            lambda: dict(
                label='Export Images',
                command=self.exportImages,
            ),
        )

    def saveAs(self):
        options = {}
        options["defaultextension"] = ".hol"
        options["filetypes"] = [("holiday files", ".hol"), ("all files", ".*")]
        if self.file is not None:
            options["initialfile"] = os.path.basename(
                re.sub(r"\.led", ".hol", self.file)
            )
            options["initialdir"] = os.path.dirname(self.file)
        filename = asksaveasfilename(**options)
        if filename:
            self._saveToPath(filename)

    def removeTest(self):
        if self.displayElements is not None and len(self.displayElements) > 1 and isinstance(
            self.displayElements[0], TestDisplayElement
        ):
            del self.displayElements[0]

    @noEditMode
    def _saveToPath(self, filename):
        elements = self.displayElements
        if len(elements) > 1 and isinstance(elements[0], TestDisplayElement):
            elements = elements[1:]
        save_playlist_atomic(filename, elements)
        self.file = filename
        self.removeTest()

    def dumpJson(self):
        if self.file is None:
            raise ValueError("No .hol file selected")
        self._saveToPath(self.file)

    def save(self):
        if self.file is None:
            self.saveAs()
        else:
            self.dumpJson()

    def addSaveMenu(self, menu):
        self._registerMenuCommand(
            menu, 'saveParentMenu',
            lambda: dict(
                label='Save',
                command=self.save,
                accelerator='CTRL-S',
            ),
        )

    def addSaveAsMenu(self, menu):
        self._registerMenuCommand(
            menu, 'saveAsParentMenu',
            lambda: dict(
                label='Save As',
                command=self.saveAs,
                accelerator='ALT-S',
            ),
        )

    @pause
    @undoable
    def addText(self, query=False):
        words_per_line = self.wordsPerLine.get()
        if query:
            choice = messagebox.askyesnocancel(
                "New Text Animation",
                "Drop letters into place?\n\n"
                "Yes: Drop (one word per line)\n"
                "No: Scroll text\n"
                "Cancel: Do not create text",
                parent=self.root,
            )
            if choice is None:
                self.cancelUndo = True
                return
            words_per_line = choice
            self.wordsPerLine.set(words_per_line)

        self.displayElements.append(
            TextDisplayElement(
                data=self.fontText,
                wordsPerLine=words_per_line,
                duration=self.duration,
                foregroundColor=self.getForegroundColor(),
                backgroundColor=self.getBackgroundColor(),
                antiAliasing=self.fontAntiAliasing.get(),
                fontPath=Vars.fonts[self.fontIndex.get()],
                transIn=copy.deepcopy(transIns[0]),
                transOut=copy.deepcopy(transOuts[0]),
            )
        )
        self.removeTest()
        savedIndex = self.displayIndex
        self.displayIndex = len(self.displayElements) - 1
        if query:
            self.fontText = ""
            added = self.queryText()
            if not added:
                # cancel was clicked so remove entry
                self.delete()
                self.cancelUndo = True
                self.displayIndex = savedIndex

        self.setDisplayElement(self.displayIndex)

    @pause
    @undoable
    def addUntil(self, query=False):
        try:
            data=calendar_date(self.fontText)
        except (ValueError, TypeError, OverflowError):
            data=local_now().date()
        self.displayElements.append(
            UntilDisplayElement(
                data=data,
                duration=self.duration,
                foregroundColor=self.getForegroundColor(),
                backgroundColor=self.getBackgroundColor(),
                antiAliasing=self.fontAntiAliasing.get(),
                fontPath=Vars.fonts[self.fontIndex.get()],
                transIn=copy.deepcopy(transIns[0]),
                transOut=copy.deepcopy(transOuts[0]),
            )
        )
        self.removeTest()
        savedIndex = self.displayIndex
        self.displayIndex = len(self.displayElements) - 1
        if query:
            self.fontText = ""
            # Creating a new Until element prompts for both pieces of
            # information: the recurring month/day and the holiday label.
            added = self.queryUntil()
            if added:
                added = self.queryUntilName()
            if not added:
                # Cancel (or invalid input) removes the partially-created
                # element, just as cancelling the original date prompt did.
                self.delete()
                self.cancelUndo = True
                self.displayIndex = savedIndex

        self.setDisplayElement(self.displayIndex)

    def addUndoMenu(self, menu):
        self._registerMenuCommand(
            menu, 'undoParentMenu',
            lambda: dict(
                label='Undo',
                command=self.undo,
                accelerator='CTRL-Z',
            ),
        )

    def addRedoMenu(self, menu):
        self._registerMenuCommand(
            menu, 'redoParentMenu',
            lambda: dict(
                label='Redo',
                command=self.redo,
                accelerator='CTRL-R',
            ),
        )

    def addCutMenu(self, menu):
        self._registerMenuCommand(
            menu, 'cutParentMenu',
            lambda: dict(
                label='Cut',
                command=lambda: self.copy(erase=True),
                accelerator='CTRL-X',
            ),
        )

    def addCopyMenu(self, menu):
        self._registerMenuCommand(
            menu, 'copyParentMenu',
            lambda: dict(
                label='Copy',
                command=lambda: self.copy(erase=False),
                accelerator='CTRL-C',
            ),
        )

    @editable
    @undoable
    def copy(self, erase=False):
        (startSelectionX, endSelectionX, startSelectionY, endSelectionY) = (
            min(self.startSelectionX, self.endSelectionX),
            max(self.startSelectionX, self.endSelectionX),
            min(self.startSelectionY, self.endSelectionY),
            max(self.startSelectionY, self.endSelectionY),
        )
        self.copyImage = self.image.crop(
            (startSelectionX, startSelectionY, endSelectionX + 1, endSelectionY + 1)
        )
        self.copyImage.load()
        if self.pasteParentMenu is not None:
            self.pasteParentMenu.entryconfigure(5, state="normal")

        if erase:

            def func(data):
                draw = ImageDraw.Draw(data)
                draw.rectangle(
                    [
                        (startSelectionX, startSelectionY),
                        (endSelectionX, endSelectionY),
                    ],
                    outline=colorTuple(self.getBackgroundColor()),
                    fill=colorTuple(self.getBackgroundColor()),
                )

            self.applyToCurrentDisplayElement(func)
        else:
            self.cancelUndo = True

    def addPasteMenu(self, menu):
        self._registerMenuCommand(
            menu, 'pasteParentMenu',
            lambda: dict(
                label='Paste',
                command=self.paste,
                accelerator='CTRL-V',
            ),
        )

    @editable
    @undoable
    def paste(self, erase=False):  # pylint: disable=unused-argument
        startSelectionX = min(self.startSelectionX, self.endSelectionX)
        startSelectionY = min(self.startSelectionY, self.endSelectionY)
        if self.copyImage:
            (iw, ih) = self.copyImage.size
            bb = (
                startSelectionX,
                startSelectionY,
                startSelectionX + iw,
                startSelectionY + ih,
            )

            def func(data):
                data.paste(self.copyImage, bb)
                data.load()
                return data

            self.applyToCurrentDisplayElement(func, assignToData=True)

    def addClearSelectionMenu(self, menu):
        self._registerMenuCommand(
            menu, 'clearSelectionParentMenu',
            lambda: dict(
                label='Clear Selection',
                command=self.clearSelection,
                accelerator='ALT-A',
            ),
        )

    def clearSelection(self):
        self.selectionOn = False
        self.paint()

    def addSelectAllMenu(self, menu):
        self._registerMenuCommand(
            menu, 'selectAllParentMenu',
            lambda: dict(
                label='Select All',
                command=self.selectAll,
                accelerator='CTRL-A',
            ),
        )

    def selectAll(self):
        self.selectionOn = True
        (
            self.startSelectionX,
            self.startSelectionY,
            self.endSelectionX,
            self.endSelectionY,
        ) = (0, 0, self.numPixelsX, self.numPixelsY)
        self.paint()

    def addNewTextMenu(self, menu):
        self._registerMenuCommand(
            menu, 'newTextParentMenu',
            lambda: dict(
                label='New Text',
                command=lambda: self.addText(query=True),
            ),
        )

    def addAddTextMenu(self, menu):
        self._registerMenuCommand(
            menu, 'addTextParentMenu',
            lambda: dict(
                label='Add Text',
                command=lambda: self.addText(query=False),
            ),
        )


    def addNewUntilMenu(self, menu):
        self._registerMenuCommand(
            menu, 'newUntilParentMenu',
            lambda: dict(
                label='New Until',
                command=lambda: self.addUntil(query=True),
            ),
        )

    def addAddUntilMenu(self, menu):
        self._registerMenuCommand(
            menu, 'addUntilParentMenu',
            lambda: dict(
                label='Add Until',
                command=lambda: self.addUntil(query=False),
            ),
        )

    @pause
    def queryImage(self, sampling=Image.LANCZOS, imageFileName=None):
        options = {}
        options["filetypes"] = [
            ("image files", ".png .tiff .jpg .jpeg .gif"),
            ("png files", ".png"),
            ("tiff files", ".tiff"),
            ("jpeg files", ".jpg .jpeg"),
            ("gif files", ".gif"),
            ("all files", ".*"),
        ]
        if self.lastImageFileName is not None:
            options["initialfile"] = os.path.basename(self.lastImageFileName)
            options["initialdir"] = os.path.dirname(self.lastImageFileName)

        if imageFileName is None:
            imageFileName = askopenfilename(**options)

        if imageFileName is not None and imageFileName != "" and imageFileName != ():
            self.lastImageFileName = imageFileName
            self.image = Image.new(
                "RGB", (self.width, self.height), colorTuple(self.backgroundColor)
            )
            try:
                with Image.open(imageFileName) as sourceImage:
                    insertImage = sourceImage.convert("RGB")
                iw, ih = insertImage.size

                # insertImage should be resized so that it
                # is not larger than self.image
                (w, h) = self.image.size
                tries = 0
                while tries < 3 and (iw > w or ih > h):
                    if insertImage.size[0] > w:
                        insertImage = insertImage.resize((w, ih * w // iw), sampling)

                    if insertImage.size[1] > h:
                        insertImage = insertImage.resize((iw * h // ih, h), sampling)

                    iw, ih = insertImage.size
                    tries += 1
                insertImage.load()
                self.image.paste(insertImage, _centered_image_box(insertImage.size, self.image.size))
                return True, self.image, imageFileName
            except Exception:
                print_exception()
                messagebox.showerror("Error", "Unsupported file type!!!")

        return False, self.image, imageFileName

    @pause
    @undoable
    def addImage(self, query=False, sampling=Image.LANCZOS, imageFileName=None):
        if self.image is None:
            self.paint()

        if query or imageFileName is not None:
            added, self.image, imageFileName = self.queryImage(
                sampling, imageFileName=imageFileName
            )
            if added:
                self.displayElements.append(
                    ImageDisplayElement(
                        data=self.image.copy(),
                        foregroundColor=colorTuple(self.getForegroundColor()),
                        backgroundColor=colorTuple(self.getBackgroundColor()),
                        transIn=transIns[0],
                        transOut=transOuts[0],
                        source=os.path.basename(imageFileName),
                    )
                )
            else:
                self.cancelUndo = True
        else:
            image = self.image.crop((0, 0, self.width, self.height))
            self.displayElements.append(
                ImageDisplayElement(
                    data=image.copy(),
                    duration=self.duration,
                    foregroundColor=colorTuple(self.getForegroundColor()),
                    backgroundColor=colorTuple(self.getBackgroundColor()),
                    transIn=transIns[0],
                    transOut=transOuts[0],
                )
            )

        self.removeTest()

        self.displayIndex = len(self.displayElements) - 1

        self.setDisplayElement(self.displayIndex)

    @staticmethod
    def _addScalingCommands(menu, callback):
        """Register available Pillow scaling modes in their usual order."""
        for name in ("LANCZOS", "BICUBIC", "BILINEAR", "NEAREST"):
            if getattr(Image, name, None) is not None:
                try:
                    menu.add_command(
                        label=f"{name.title()} Scaling",
                        command=lambda name=name: callback(sampling=getattr(Image, name)),
                    )
                except (RuntimeError, TclError):
                    logging.warning("Unable to register %s scaling menu command", name)

    def _addScalingSubmenu(self, menu, label, callback):
        """Create a scaling submenu under its owning menu."""
        submenu = Menu(menu)
        menu.add_cascade(label=label, menu=submenu)
        self._addScalingCommands(submenu, callback)

    def addNewImageMenu(self, menu):
        if self.newImageParentMenu is None:
            self.newImageParentMenu = menu

            self._addScalingSubmenu(
                menu, "New Image", lambda **kwargs: self.addImage(query=True, **kwargs)
            )

    def addAddImageMenu(self, menu):
        self._registerMenuCommand(
            menu, 'addImageParentMenu',
            lambda: dict(
                label='Add Image',
                command=lambda: self.addImage(query=False),
            ),
        )

    @pause
    def queryVideo(self, videoFileName=None):
        options = {}
        options["filetypes"] = [
            ("animated files", ".mp4 .mov .gif"),
            ("mp4 files", ".mp4"),
            ("mov files", ".mov"),
            ("gif files", ".gif"),
            ("all files", ".*"),
        ]

        video = None

        if self.lastVideoFileName is not None:
            options["initialfile"] = os.path.basename(self.lastVideoFileName)
            options["initialdir"] = os.path.dirname(self.lastVideoFileName)

        if videoFileName is None:
            videoFileName = askopenfilename(**options)

        if videoFileName is not None and videoFileName != "" and videoFileName != ():
            try:
                with open(videoFileName, "rb") as video:
                    video = video.read()

                self.lastVideoFileName = videoFileName
            except Exception:
                print_exception()
                messagebox.showerror("Error", "Unsupported file type!!!")

        return video, videoFileName

    @pause
    @undoable
    def addVideo(self, sampling=Image.LANCZOS, videoFileName=None):
        video, videoFileName = self.queryVideo(videoFileName)
        if video:
            self.displayElements.append(
                VideoDisplayElement(
                    data=video,
                    sampling=sampling,
                    transIn=Transition(name="No In"),
                    transOut=Transition(name="No Out"),
                    source=os.path.basename(videoFileName),
                )
            )
            self.removeTest()
            self.displayIndex = len(self.displayElements) - 1
            self.setDisplayElement(self.displayIndex)
        else:
            self.cancelUndo = True

    def addNewVideoMenu(self, menu):
        if self.newVideoParentMenu is None:
            self.newVideoParentMenu = menu

            self._addScalingSubmenu(
                menu, "New Video", lambda **kwargs: self.addVideo(**kwargs)
            )

    @pause
    def exportImage(self):
        options = {}
        options["filetypes"] = [
            ("png files", ".png"),
            ("tiff files", ".tiff"),
            ("jpeg files", ".jpg"),
            ("gif files", ".gif"),
            ("all files", ".*"),
        ]
        if self.lastImageFileName is not None:
            options["initialfile"] = os.path.basename(self.lastImageFileName)
            options["initialdir"] = os.path.dirname(self.lastImageFileName)
        imageFileName = asksaveasfilename(**options)
        if imageFileName is not None and imageFileName != "":
            self.image.save(imageFileName)

    @pause
    @undoable
    def replaceImage(self, sampling=Image.LANCZOS):
        if isinstance(self.displayElements[self.displayIndex], ImageDisplayElement):
            added, self.image, _imageFileName = self.queryImage(sampling)
            if added:
                self.displayElements[self.displayIndex].setImage(self.image)
                self.updateListBox()
                self.redraw(True)
            else:
                self.cancelUndo = True
        else:
            self.cancelUndo = True
            messagebox.showerror("Error", "Can not replace image of text element")

    @pause
    @undoable
    def delete(self):
        self._releasePlaylistVideos((self.displayElements[self.displayIndex],))
        del self.displayElements[self.displayIndex]
        if len(self.displayElements) == 0:
            self.displayElements.append(TestDisplayElement())
        self.displayIndex = max(self.displayIndex, len(self.displayElements))
        self.setDisplayElement(self.displayIndex)

    @pause
    def deleteAll(self):
        self._releasePlaylistVideos(self.displayElements)
        self.displayElements[:] = []
        self.displayElements.append(TestDisplayElement())
        self.setDisplayElement(self.displayIndex)
        self.file = None

    def addDeleteMenu(self, menu):
        if self.deleteParentMenu is None:
            self.deleteParentMenu = menu
            menu.add_command(label="Delete", command=self.delete)
            menu.add_command(label="Delete All", command=self.deleteAll)

    @pause
    @undoable
    def move(self, direction):
        oldIndex = self.displayIndex
        newIndex = oldIndex + direction
        if 0 <= newIndex < len(self.displayElements) and newIndex != oldIndex:
            self.displayElements.insert(newIndex, self.displayElements.pop(oldIndex))
            self.setDisplayElement(newIndex)
        else:
            self.cancelUndo = True

    @pause
    def reorderPlaylist(self, source, target):
        if not (0 <= source < len(self.displayElements) and
                0 <= target < len(self.displayElements)) or source == target:
            return
        self.setDisplayElementUpdateUndo(source)
        self.move(target - source)

    def addMoveUpMenu(self, menu):
        self._registerMenuCommand(
            menu, 'moveUpParentMenu',
            lambda: dict(
                label='Move Up',
                command=lambda: self.move(-1),
                accelerator='CTRL-UP',
            ),
        )

    def addMoveDownMenu(self, menu):
        self._registerMenuCommand(
            menu, 'moveDownParentMenu',
            lambda: dict(
                label='Move Down',
                command=lambda: self.move(+1),
                accelerator='CTRL-DOWN',
            ),
        )

    def updateFromDisplayElement(self):
        de = self.displayElements[self.displayIndex]

        sync_editor(self, de, print_exception)

    @noEditMode
    def setDisplayElement(self, index):
        if index >= len(self.displayElements):
            index = len(self.displayElements) - 1
        index = max(index, 0)
        self.displayIndex = index
        self.updateFromDisplayElement()
        self._refreshPlaylist()

    def prior(self):
        self.setDisplayElement(self.displayIndex - 1)

    def next(self):
        self.setDisplayElement(self.displayIndex + 1)

    def home(self):
        self.setDisplayElement(0)

    def end(self):
        self.setDisplayElement(len(self.displayElements) - 1)

    @updateUndoMenu
    def setDisplayElementUpdateUndo(self, index):
        self.setDisplayElement(index)
        undo_history.replace_current(self)
        self.paint(force=True)

    def _refreshPlaylist(self):
        """Refresh playlist entries and repaint only when playback is paused."""
        self.updateListBox()
        if not self.animate:
            self.paint()

    def updateListBox(self):
        # clear
        if self.listbox:
            for child in self.listbox.buttons.winfo_children():
                child.destroy()

            index = 0
            for displayElement in self.displayElements:
                button = displayElement.getButton(
                    self.listbox.buttons, self.canvas["width"], 68
                )
                button.pack(fill=X, expand=1)
                button.config(
                    command=lambda index=index: self.setDisplayElementUpdateUndo(index)
                )
                self.listbox.bind_drag(button, index, self.reorderPlaylist)
                index += 1
            self.listbox.scroll_to(self.displayIndex)

    def getFont(self):
        return ImageFont.truetype(Vars.fonts[self.fontIndex.get()], self.numPixelsY)

    @undoable
    def callDisplayElementFunc(self, funcName, arg=None, update=True):
        try:
            if arg is not None:
                getattr(self.displayElements[self.displayIndex], funcName)(arg)
            else:
                getattr(self.displayElements[self.displayIndex], funcName)()

            if update:
                self._refreshPlaylist()
        except Exception:
            self.cancelUndo = True
            print_exception(funcName)

    def addFontChooser(self, menu, element_type):
        menu.add_command(label="Select Font...", command=self.queryFont)
        if not hasattr(self, "fontChooserMenus"):
            self.fontChooserMenus = []
        self.fontChooserMenus.append((menu, menu.index("end"), element_type))

    def updateFontChooserMenus(self):
        element = (self.displayElements[self.displayIndex]
                   if 0 <= self.displayIndex < len(self.displayElements) else None)
        for menu, index, element_type in getattr(self, "fontChooserMenus", []):
            enabled = isinstance(element, element_type)
            label = f"Font: {font_name(element.fontPath)}..." if enabled else "Select Font..."
            menu.entryconfigure(index, label=label, state="normal" if enabled else "disabled")

    def updateTextMenuLabels(self):
        self.updateTextAnimationSpeedMenu()
        self.updateFontChooserMenus()

    def queryFont(self):
        if not 0 <= self.displayIndex < len(self.displayElements):
            return False
        element = self.displayElements[self.displayIndex]
        if not isinstance(element, (TextDisplayElement, UntilDisplayElement)):
            return False
        was_animated = self.animate
        self.setAnimation(False)
        try:
            dialog = FontDialog(self.root, element, Vars.fonts)
            if dialog.value is not None and dialog.value != element.fontPath:
                self.setFontPath(dialog.value)
                self.updateFontChooserMenus()
                return True
            return False
        finally:
            self.setAnimation(was_animated)

    def discoverFonts(self):
        """Populate the font chooser catalog without creating a submenu."""
        for dName, _sdName, fList in os.walk("/usr/share/fonts/"):
            for fileName in fList:
                if fnmatch.fnmatch(fileName, "*Sans*.ttf") and not re.match(
                    ".*(armenian|georgian|hebrew|ethiopic|arabic|japanese).*",
                    fileName, re.I,
                ):
                    fontPath = os.path.join(dName, fileName)
                    if fontPath not in Vars.fonts:
                        Vars.fonts.append(fontPath)

        for dName, _sdName, fList in os.walk("/home/pi/.fonts/"):
            for fileName in fList:
                if fnmatch.fnmatch(fileName, "*.ttf") and not re.match(".*problem.*", dName):
                    fontPath = os.path.join(dName, fileName)
                    if fontPath not in Vars.fonts:
                        Vars.fonts.append(fontPath)

    def addAntiAliasingMenu(self, menu):
        if self.antiAliasParentMenu is None:
            self.antiAliasParentMenu = menu
            menu.add_checkbutton(
                label="Font Anti-Aliasing",
                variable=self.fontAntiAliasing,
                command=lambda: self.callDisplayElementFunc(
                    "setAntiAliasing", self.fontAntiAliasing.get()
                ),
                onvalue=True,
                offvalue=False,
            )

    def _setTextAdjustment(self, field, setter, value, label, passToDisplayElement):
        setattr(self, field, value)
        if passToDisplayElement:
            self.callDisplayElementFunc(setter, value)
        menu = getattr(self, field + "ParentMenu")
        if menu is not None:
            menu.entryconfigure(getattr(self, field + "MenuIndex"), label="%s: %d px" % (label, value))

    def setAdjYText(self, adjYText, passToDisplayElement=True):
        self._setTextAdjustment("adjYText", "setAdjYText", adjYText, "Adjust Y Offset", passToDisplayElement)

    def queryAdjYText(self):
        self._queryNumericProperty(
            self.setAdjYText,
            self.adjYText,
            title='Adjust Y Offset',
            label='Pixels:',
            from_=-min(self.numPixelsY * 5, self.height // 2),
            to=min(self.numPixelsY * 5, self.height // 2),
        )

    def addAdjYTextMenu(self, menu):
        if self.adjYTextParentMenu is None:
            self.adjYTextParentMenu = menu
            menu.add_command(label="Adjust Y Offset: 0 px", command=self.queryAdjYText)
            self.adjYTextMenuIndex = menu.index("end")

    def setAdjHeightText(self, adjHeightText, passToDisplayElement=True):
        self._setTextAdjustment("adjHeightText", "setAdjHeightText", adjHeightText, "Adjust Text Height", passToDisplayElement)

    def queryAdjHeightText(self):
        self._queryNumericProperty(
            self.setAdjHeightText,
            self.adjHeightText,
            title='Adjust Height Offset',
            label='Pixels:',
            from_=-min(self.numPixelsY * 5, self.height // 2),
            to=min(self.numPixelsY * 5, self.height // 2),
        )

    def addAdjHeightTextMenu(self, menu):
        if self.adjHeightTextParentMenu is None:
            self.adjHeightTextParentMenu = menu
            menu.add_command(
                label="Adjust Height Offset: 0 px",
                command=self.queryAdjHeightText,
            )
            self.adjHeightTextMenuIndex = menu.index("end")

    def setFontText(self, fontText, passToDisplayElement=True):
        self.fontText = fontText

        if passToDisplayElement:
            self.callDisplayElementFunc("setText", fontText)

        if self.setTextParentMenu is not None:
            self.setTextParentMenu.entryconfigure(1, label="Set Text: %s" % (fontText))

    def setFontPath(self, fontPath, passToDisplayElement=True):
        try:
            newIndex = Vars.fonts.index(fontPath)
            self.fontIndex.set(newIndex)  # will update menu too
            if passToDisplayElement:
                self.callDisplayElementFunc("setFontPath", fontPath)
        except Exception:
            print_exception()

    def _setVideoProperty(self, value, variableName, setterName,
                          passToDisplayElement, menuIndex=None, menuLabel=None):
        if value is None:
            return
        variable = getattr(self, variableName)
        variable.set(value)
        if menuIndex is not None and self.videoMenu is not None:
            self.videoMenu.entryconfigure(
                menuIndex, label="%s: %d" % (menuLabel, variable.get())
            )
        if passToDisplayElement:
            self.callDisplayElementFunc(setterName, value)

    def getRepeatCnt(self):
        return self.repeatCnt.get()

    def setRepeatCnt(self, repeatCnt, passToDisplayElement=True):
        self._setVideoProperty(repeatCnt, 'repeatCnt', "setRepeatCnt", passToDisplayElement, 1, 'Repeat Cnt')

    def getStartIndex(self):
        return self.startIndex.get()

    def setStartIndex(self, startIndex, passToDisplayElement=True):
        self._setVideoProperty(startIndex, 'startIndex', "setStartIndex", passToDisplayElement, 2, 'Start Index')

    def getStopIndex(self):
        return self.stopIndex.get()

    def setStopIndex(self, stopIndex, passToDisplayElement=True):
        self._setVideoProperty(stopIndex, 'stopIndex', "setStopIndex", passToDisplayElement, 3, 'Stop Index')

    def setMaxIndex(self, maxIndex, passToDisplayElement=True):
        self._setVideoProperty(maxIndex, 'maxIndex', "setMaxIndex", passToDisplayElement)

    def getCropTop(self):
        return self.cropTop.get()

    def setCropTop(self, cropTop, passToDisplayElement=True):
        self._setVideoProperty(cropTop, 'cropTop', "setCropTop", passToDisplayElement, 4, 'Crop Top Pixels')

    def getCropBottom(self):
        return self.cropBottom.get()

    def setCropBottom(self, cropBottom, passToDisplayElement=True):
        self._setVideoProperty(cropBottom, 'cropBottom', "setCropBottom", passToDisplayElement, 5, 'Crop Bottom Pixels')

    def getCropLeft(self):
        return self.cropLeft.get()

    def setCropLeft(self, cropLeft, passToDisplayElement=True):
        self._setVideoProperty(cropLeft, 'cropLeft', "setCropLeft", passToDisplayElement, 6, 'Crop Left Pixels')

    def getCropRight(self):
        return self.cropRight.get()

    def setCropRight(self, cropRight, passToDisplayElement=True):
        self._setVideoProperty(cropRight, 'cropRight', "setCropRight", passToDisplayElement, 7, 'Crop Right Pixels')

    def getCropWidth(self):
        return self.cropWidth.get()

    def setCropWidth(self, cropWidth, passToDisplayElement=True):
        self._setVideoProperty(cropWidth, 'cropWidth', "setCropWidth", passToDisplayElement)

    def getCropHeight(self):
        return self.cropHeight.get()

    def setCropHeight(self, cropHeight, passToDisplayElement=True):
        self._setVideoProperty(cropHeight, 'cropHeight', "setCropHeight", passToDisplayElement)

    def getTransIn(self):
        ti = {preset.name: preset for preset in transIns}[self.transInName.get()]
        ti.duration = self.transInDuration
        ti.steps = self.transInSteps
        return ti

    def _setTransition(self, direction, transition, presets, passToDisplayElement):
        if transition is None:
            return
        if transition.name not in {preset.name for preset in presets}:
            return

        prefix = "trans" + direction
        getattr(self, prefix + "Name").set(transition.name)
        setattr(self, prefix + "Duration", transition.duration)
        setattr(self, prefix + "Steps", transition.steps)
        getattr(self, prefix + "UseOther").set(transition.useOther)
        menu = getattr(self, prefix + "Menu")
        if menu is not None:
            menu.entryconfigure(1, label="Speed: %d ms" % transition.duration)
            menu.entryconfigure(2, label="Steps: %d" % transition.steps)
        if passToDisplayElement:
            self.callDisplayElementFunc("setTrans" + direction, transition)

    def setTransIn(self, transIn, passToDisplayElement=True):
        self._setTransition("In", transIn, transIns, passToDisplayElement)

    def getTransOut(self):
        return {preset.name: preset for preset in transOuts}[self.transOutName.get()]

    def setTransOut(self, transOut, passToDisplayElement=True):
        self._setTransition("Out", transOut, transOuts, passToDisplayElement)

    def updateTextAnimationSpeedMenu(self):
        menu = getattr(self, "textAnimationSpeedMenu", None)
        if menu is None:
            return
        element = (self.displayElements[self.displayIndex]
                   if 0 <= self.displayIndex < len(self.displayElements) else None)
        enabled = isinstance(element, TextDisplayElement) and element.wordsPerLine
        label = "Drop Animation Speed..."
        if enabled:
            speed = element.animationSpeed
            description = ("Very Fast" if speed <= 5 else "Fast" if speed < 20
                           else "Normal" if speed == 20 else "Slow" if speed < 100
                           else "Very Slow")
            label = f"Drop Animation Speed: {speed} ms ({description})..."
        menu.entryconfigure(self.textAnimationSpeedIndex, label=label,
                            state="normal" if enabled else "disabled")

    @pause
    def queryTextAnimationSpeed(self):
        element = self.displayElements[self.displayIndex]
        if not isinstance(element, TextDisplayElement) or not element.wordsPerLine:
            return False
        dialog = NumberDialog(self.root, element.animationSpeed,
                              title="Drop Animation Speed",
                              label="Milliseconds per frame (lower is faster):",
                              from_=1, to=200)
        if dialog.value is not None:
            self.callDisplayElementFunc("setAnimationSpeed", dialog.value)
            self.updateTextAnimationSpeedMenu()
            return True
        return False

    @pause
    def queryText(self):
        text = self.fontText
        dialog = TextDialog(self.root, title="Enter Text To Scroll Display", text=text)
        if dialog.text is not None and dialog.text != "":
            self.setFontText(dialog.text)
            return True

        return False

    def addSetTextMenu(self, menu):
        if self.setTextParentMenu is None:
            self.setTextParentMenu = menu
            menu.add_command(command=self.queryText)
            self.setFontText(self.fontText, passToDisplayElement=False)

    @pause
    def queryUntil(self):
        current = ""
        try:
            element = self.displayElements[self.displayIndex]
            if isinstance(element, UntilDisplayElement):
                current = element.data.strftime("%m/%d")
        except (IndexError, AttributeError, TypeError):
            pass

        dialog = TextDialog(
            self.root, title="Enter Holiday Month/Day (MM/DD)", text=current
        )
        if dialog.text is None:
            return False

        value = dialog.text.strip()
        try:
            # Validate month/day independently of the current year so dates such
            # as 02/29 remain valid recurring holidays.
            month, day = map(int, value.split("/"))
            calendar_date(f"{month}/{day}")
        except ValueError:
            messagebox.showerror(
                "Invalid Holiday Date",
                "Enter the holiday as month/day, for example 12/25.",
                parent=self.root,
            )
            return False

        self.callDisplayElementFunc("setDate", value)
        if self.setUntilParentMenu is not None and self.setUntilMenuIndex is not None:
            self.setUntilParentMenu.entryconfigure(
                self.setUntilMenuIndex, label="Holiday Date: %s" % value
            )
        return True

    @pause
    def queryUntilName(self):
        current = "holiday"
        try:
            element = self.displayElements[self.displayIndex]
            if isinstance(element, UntilDisplayElement):
                current = element.holidayName
        except (IndexError, AttributeError, TypeError):
            pass

        dialog = TextDialog(self.root, title="Enter Holiday Name", text=current)
        if dialog.text is None:
            return False

        value = dialog.text.strip()
        if not value:
            messagebox.showerror(
                "Invalid Holiday Name",
                "Enter a holiday name, for example Christmas.",
                parent=self.root,
            )
            return False

        self.callDisplayElementFunc("setHolidayName", value)
        if self.setUntilParentMenu is not None and self.setUntilNameMenuIndex is not None:
            self.setUntilParentMenu.entryconfigure(
                self.setUntilNameMenuIndex, label="Holiday Name: %s" % value
            )
        return True

    def addSetUntilMenu(self, menu):
        if self.setUntilParentMenu is None:
            self.setUntilParentMenu = menu
            menu.add_command(label="Holiday Date: Enter MM/DD", command=self.queryUntil)
            # Tk menus have a tear-off entry at index 0 by default. Store the
            # actual command-entry index rather than assuming it is zero.
            self.setUntilMenuIndex = menu.index("end")
            menu.add_command(label="Holiday Name: holiday", command=self.queryUntilName)
            self.setUntilNameMenuIndex = menu.index("end")

    def getForegroundColor(self):
        return self.foregroundColor

    def _setColor(self, attribute, setter, menuIndex, color, passToDisplayElement):
        """Update a controller color, its element and its menu entry."""
        setattr(self, attribute, color)
        if passToDisplayElement:
            self.callDisplayElementFunc(setter, color)

        currentColor = getattr(self, attribute)
        if self.colorMenu is not None:
            cc = contrastColor(currentColor)
            menuColor = colorString(currentColor)
            self.colorMenu.entryconfigure(
                menuIndex,
                foreground=cc,
                activeforeground=cc,
                background=menuColor,
                activebackground=menuColor,
            )
        setattr(self, attribute, colorTuple(currentColor))

    def setForegroundColor(self, foregroundColor, passToDisplayElement=True):
        self._setColor("foregroundColor", "setForegroundColor", 1,
                       foregroundColor, passToDisplayElement)

    def getBackgroundColor(self):
        return self.backgroundColor

    def setBackgroundColor(self, backgroundColor, passToDisplayElement=True):
        self._setColor("backgroundColor", "setBackgroundColor", 2,
                       backgroundColor, passToDisplayElement)

    def swapColors(self):
        (foregroundColor, backgroundColor) = (
            self.backgroundColor,
            self.foregroundColor,
        )
        self.setForegroundColor(foregroundColor)
        self.setBackgroundColor(backgroundColor)

    def setGrabForegroundFromGrid(self, val):
        self.grabForegroundFromGrid = val
        if val:
            self.root.config(cursor="dotbox")  # "tcross")

    def foregroundFromGrid(self):
        pixels = self.image.load()
        self.setForegroundColor(colorString(pixels[self.startGridX, self.startGridY]))
        self.grabForegroundFromGrid = False
        self.root.config(cursor="")

    def foregroundFromPalette(self):
        self.setForegroundColor(
            hsvPaletteColor(
                (self.startGridX, self.numPixelsX),
                (self.startGridY, self.numPixelsY),
                self.grabFromPaletteHValue,
                self.grabFromPaletteSRange,
                self.grabFromPaletteVRange,
            )
        )
        self.grabForegroundFromPalette = False
        self.paint()

    def setGrabBackgroundFromGrid(self, val):
        self.grabBackgroundFromGrid = val
        if val:
            self.root.config(cursor="dotbox")  # "tcross")

    def backgroundFromGrid(self):
        pixels = self.image.load()
        self.setBackgroundColor(colorString(pixels[self.startGridX, self.startGridY]))
        self.grabBackgroundFromGrid = False
        self.root.config(cursor="")

    def backgroundFromPalette(self):
        self.setBackgroundColor(
            hsvPaletteColor(
                (self.startGridX, self.numPixelsX),
                (self.startGridY, self.numPixelsY),
                self.grabFromPaletteHValue,
                self.grabFromPaletteSRange,
                self.grabFromPaletteVRange,
            )
        )
        self.grabBackgroundFromPalette = False
        self.paint()

    def queryColor(self, getFunc, setFunc):
        (_colorArray, colorString) = askcolor(getFunc())
        if colorString is not None:
            setFunc(colorString)

    def redsPalette(self, palette_type):
        self.palette(palette_type, 0 / 360.0, (0.75, 1.0), (1.0, 0.75))

    def orangesPalette(self, palette_type):
        self.palette(palette_type, 20 / 360.0, (0.5, 1.0), (1.0, 0.5))

    def yellowsPalette(self, palette_type):
        self.palette(palette_type, 45 / 360.0, (0.75, 1.0), (1.0, 0.75))

    def greensPalette(self, palette_type):
        self.palette(palette_type, 90 / 360.0, (0.5, 1.0), (1.0, 0.5))

    def lightBluesPalette(self, palette_type):
        self.palette(palette_type, 180 / 360.0, (0.5, 1.0), (1.0, 0.5))

    def bluesPalette(self, palette_type):
        self.palette(palette_type, 230 / 360.0, (0.5, 1.0), (1.0, 0.5))

    def violetsPalette(self, palette_type):
        self.palette(palette_type, 280 / 360.0, (0.5, 1.0), (1.0, 0.5))

    def palette(self, palette_type, hValue, sRange, vRange):
        if palette_type == Vars.FOREGROUND:
            self.grabForegroundFromPalette = True
        else:
            self.grabBackgroundFromPalette = True

        self.grabFromPaletteHValue = hValue
        self.grabFromPaletteSRange = sRange
        self.grabFromPaletteVRange = vRange

        sc = self.canvas
        width = float(sc.winfo_width())
        height = float(sc.winfo_height())
        stepX = width / self.numPixelsX
        stepY = height / self.numPixelsY

        if stepX >= 1 and stepY >= 1:
            px = 0
            ix = 0
            while math.ceil(px) < width:
                py = 0
                iy = 0
                while math.ceil(py) < height:
                    color = hsvPaletteColor(
                        (ix, self.numPixelsX),
                        (iy, self.numPixelsY),
                        hValue,
                        sRange,
                        vRange,
                    )

                    self.canvas.create_rectangle(
                        [
                            [math.ceil(px), math.ceil(py)],
                            [math.ceil(px + stepX), math.ceil(py + stepY)],
                        ],
                        fill=color,
                    )

                    py += stepY
                    iy += 1
                px += stepX
                ix += 1

    def getColorMenu(self, menu):
        if self.colorMenu is None:
            self.colorMenu = Menu(menu)
            self.colorMenu.add_command(
                label="Foreground",
                command=lambda: self.queryColor(
                    self.getForegroundColor, self.setForegroundColor
                ),
            )
            self.colorMenu.add_command(
                label="Background",
                command=lambda: self.queryColor(
                    self.getBackgroundColor, self.setBackgroundColor
                ),
            )
            self.colorMenu.add_command(label="Swap Colors", command=self.swapColors)
            self.colorMenu.add_command(
                label="Foreground From Grid",
                command=lambda: self.setGrabForegroundFromGrid(True),
            )
            self.colorMenu.add_command(
                label="Background From Grid",
                command=lambda: self.setGrabBackgroundFromGrid(True),
            )


            # set the menu items to the proper color
            self.setForegroundColor(self.foregroundColor)
            self.setBackgroundColor(self.backgroundColor)
        return self.colorMenu

    def setDuration(self, duration, passToDisplayElement=True):
        self.duration = duration

        if passToDisplayElement:
            self.callDisplayElementFunc("setDuration", duration)

        if self.animationMenu is not None:
            self.animationMenu.entryconfigure(
                4, label="Duration: %d ms" % self.duration
            )

    def toggleEditMode(self):
        if not self.editMode:
            if self.animate:
                self.setAnimation(False)
            if self.autoSunSetRise:
                self.setAutoSunSetRise(False)

        self.setEditMode(not self.editMode)
        self.paint(force=True)

    def setEditMode(self, editMode):
        self.editMode = editMode
        Vars.EDITMODE = editMode
        if self.imageMenu is not None:
            if editMode:
                self.imageMenu.entryconfigure(4, label="Disable Edit Mode")
                self.editFrame.config(
                    highlightbackground="red", highlightcolor="orange"
                )
                state = "normal"
                if self.transInSave is None:
                    self.transInSave = self.displayElements[self.displayIndex].transIn
                    self.displayElements[self.displayIndex].transIn = copy.deepcopy(
                        transIns[0]
                    )
                    self.transOutSave = self.displayElements[self.displayIndex].transOut
                    self.displayElements[self.displayIndex].transOut = copy.deepcopy(
                        transOuts[0]
                    )

            else:
                self.imageMenu.entryconfigure(4, label="Enable Edit Mode")
                self.editFrame.config(
                    highlightbackground="grey", highlightcolor="white"
                )
                state = "disabled"
                if not self.transInSave is None:
                    self.displayElements[self.displayIndex].transIn = self.transInSave
                    self.transInSave = None
                    self.displayElements[self.displayIndex].transOut = self.transOutSave
                    self.transOutSave = None
                    self.updateListBox()
            lastIndex = self.imageMenu.index("end")
            for mi in range(5, lastIndex + 1):
                if not re.match(".*sep.*", self.imageMenu.type(mi), re.I):
                    self.imageMenu.entryconfigure(mi, state=state)
        self.paint(force=True)

    def toggleAnimation(self):
        if not self.animate:
            if self.editMode:
                self.setEditMode(False)
            if self.autoSunSetRise:
                self.setAutoSunSetRise(False)

        self.setAnimation(not self.animate)

    def toggleAutoSunSetRise(self):
        self.setAutoSunSetRise(not self.autoSunSetRise)

    @noEditMode
    def stepAnimationForward(self):
        self.displayElements[self.displayIndex].stepAnimationForward()
        self.paint()

    @noEditMode
    def stepAnimationBackward(self):
        self.displayElements[self.displayIndex].stepAnimationBackward()
        self.paint()

    def setAnimation(self, animate):
        self.animate = animate

        if self.animationMenu is not None:
            if self.animate:
                self.animationMenu.entryconfigure(1, label="Stop")
                self.animationMenu.entryconfigure(2, state=DISABLED)
                self.animationMenu.entryconfigure(3, state=DISABLED)
                self.poll()
            else:
                self.animationMenu.entryconfigure(1, label="Start")
                self.animationMenu.entryconfigure(2, state=ACTIVE)
                self.animationMenu.entryconfigure(3, state=ACTIVE)
                self.paint()

    def setAutoSunSetRise(self, autoSunSetRise):
        self.autoSunSetRise = autoSunSetRise
        if self.animationMenu is not None:
            if self.autoSunSetRise:
                self.animationMenu.entryconfigure(5, label="Stop Auto Sunset/Sunrise")
                self.poll()
            else:
                self.animationMenu.entryconfigure(5, label="Start Auto Sunset/Sunrise")

    def queryDuration(self):
        self._queryNumericProperty(
            self.setDuration, self.duration,
            title="Set Animation Duration/Speed", from_=self.minDuration,
        )

    def getAnimationMenu(self, menu):
        if self.animationMenu is None:
            self.animationMenu = Menu(menu)
            self.animationMenu.add_command(command=self.toggleAnimation, underline=0)
            self.animationMenu.add_command(
                label="Step Forward",
                command=self.stepAnimationForward,
                underline=5,
                accelerator="SPC",
            )
            self.animationMenu.add_command(
                label="Step Backward",
                command=self.stepAnimationBackward,
                underline=5,
                accelerator="DEL",
            )
            self.animationMenu.add_command(command=self.queryDuration, underline=0)
            self.animationMenu.add_command(command=self.toggleAutoSunSetRise)
            self.setDuration(self.duration)
            self.setAnimation(self.animate)
            self.setAutoSunSetRise(self.autoSunSetRise)
        return self.animationMenu

    @pause
    def queryTransInDuration(self):
        self._queryNumericProperty(
            self.setTransInDuration,
            self.transInDuration,
            title='Set Transition Speed',
            label='Speed:',
            from_=self.minDuration,
        )

    @pause
    def queryTransOutDuration(self):
        self._queryNumericProperty(
            self.setTransOutDuration,
            self.transOutDuration,
            title='Set Transition Speed',
            label='Speed:',
            from_=self.minDuration,
        )

    @staticmethod
    def _validateTransitionDuration(duration):
        """Match .hol transition duration rules before mutating GUI state."""
        if type(duration) is not int or duration < 0:
            raise ValueError("transition duration must be a nonnegative integer")
        return duration

    def _setTransitionParameter(self, direction, parameter, value, passToDisplayElement):
        """Apply a validated transition setting to the GUI, element, and presets."""
        is_in = direction == "In"
        setattr(self, "trans%s%s" % (direction, parameter), value)

        if passToDisplayElement:
            self.callDisplayElementFunc("setTrans%s%s" % (direction, parameter), value)

        menu = self.transInMenu if is_in else self.transOutMenu
        if menu is not None:
            if parameter == "Duration":
                menu.entryconfigure(1, label="Speed: %d ms" % value)
            else:
                menu.entryconfigure(2, label="Steps: %d" % value)

        presets = transIns if is_in else transOuts
        attribute = "duration" if parameter == "Duration" else "steps"
        for transition in presets:
            setattr(transition, attribute, value)

    def setTransInDuration(self, duration, passToDisplayElement=True):
        duration = self._validateTransitionDuration(duration)
        self._setTransitionParameter("In", "Duration", duration, passToDisplayElement)

    def setTransOutDuration(self, duration, passToDisplayElement=True):
        duration = self._validateTransitionDuration(duration)
        self._setTransitionParameter("Out", "Duration", duration, passToDisplayElement)

    @pause
    def queryTransInSteps(self):
        self._queryNumericProperty(
            self.setTransInSteps,
            self.transInSteps,
            label='Steps:',
            from_=1,
            to=self.numPixelsX * self.numPixelsY,
        )

    @pause
    def queryTransOutSteps(self):
        self._queryNumericProperty(
            self.setTransOutSteps,
            self.transOutSteps,
            label='Steps:',
            from_=1,
            to=self.numPixelsX * self.numPixelsY,
        )

    def setTransInSteps(self, steps, passToDisplayElement=True):
        if type(steps) is not int:
            raise ValueError("transition steps must be an integer")
        self._setTransitionParameter("In", "Steps", steps, passToDisplayElement)

    def setTransOutSteps(self, steps, passToDisplayElement=True):
        if type(steps) is not int:
            raise ValueError("transition steps must be an integer")
        self._setTransitionParameter("Out", "Steps", steps, passToDisplayElement)

    def _setTransitionUseOther(self, direction, variable, offset, neighborSetter, preset):
        self.callDisplayElementFunc("setTrans" + direction + "UseOther", variable.get())
        if variable.get():
            originalIndex = self.displayIndex
            neighborIndex = (originalIndex + offset) % len(self.displayElements)
            if neighborIndex != originalIndex:
                self.displayIndex = neighborIndex
                try:
                    self.callDisplayElementFunc(neighborSetter, preset)
                finally:
                    self.displayIndex = originalIndex
                self._refreshPlaylist()

    def setTransInUseOther(self):
        self._setTransitionUseOther("In", self.transInUseOther, -1, "setTransOut", transOuts[0])

    def setTransOutUseOther(self):
        self._setTransitionUseOther("Out", self.transOutUseOther, 1, "setTransIn", transIns[0])

    def _buildTransitionSubmenu(self, menu, label, duration, steps,
                                queryDuration, querySteps, otherLabel,
                                useOther, setUseOther, transitions, selection, select):
        submenu = Menu(menu)
        self.transitionMenu.add_cascade(label=label, menu=submenu)
        submenu.add_command(label="Speed: %d ms" % duration, command=queryDuration)
        submenu.add_command(label="Steps: %d" % steps, command=querySteps)
        submenu.add_checkbutton(label=otherLabel, variable=useOther,
                                command=setUseOther, onvalue=True, offvalue=False)
        submenu.add_separator()
        # Use names as stable radio values shared across all effect categories.
        categories = (
            ("Basic", ("Fade In", "Fade Out", "Zoom In", "Zoom Out")),
            ("Scrolling", tuple(f"{heading} {suffix}"
                                for heading in ("East", "West", "North", "South",
                                                "North East", "North West",
                                                "South East", "South West")
                                for suffix in ("In", "Out"))),
            ("Geometric Reveals", ("Spiral In", "Spiral Out", *REVEAL_NAMES)),
            ("Motion", MOTION_NAMES),
            ("Pixel & Mosaic", ("Random", *PIXEL_MOSAIC_NAMES)),
            ("Distortion", DISTORTION_NAMES),
            ("Seasonal", ("Snow", "Autumn Leaves", "Hearts", "Shamrocks",
                          "Flower Petals", "Christmas Ornaments", *DECORATIVE_NAMES)),
            ("Other Effects", ()),
        )
        category_by_name = {name: category for category, names in categories for name in names}
        grouped = {category: [] for category, _ in categories}
        for transition in transitions:
            options = dict(label=transition.name, variable=selection, value=transition.name, command=select)
            if transition.isNone:
                submenu.add_radiobutton(**options)
            else:
                grouped[category_by_name.get(transition.name, "Other Effects")].append(options)
        for category, entries in grouped.items():
            if entries:
                effects = Menu(submenu, tearoff=False)
                submenu.add_cascade(label=category, menu=effects)
                for options in entries:
                    effects.add_radiobutton(**options)
        return submenu

    def getTransitionsMenu(self, menu):
        if self.transitionMenu is None:
            self.transitionMenu = Menu(menu)
            self.transInMenu = self._buildTransitionSubmenu(
                menu, "In", self.transInDuration, self.transInSteps,
                self.queryTransInDuration, self.queryTransInSteps, "With Previous",
                self.transInUseOther, self.setTransInUseOther, transIns,
                self.transInName, lambda: self.setTransIn(self.getTransIn()),
            )
            self.transOutMenu = self._buildTransitionSubmenu(
                menu, "Out", self.transOutDuration, self.transOutSteps,
                self.queryTransOutDuration, self.queryTransOutSteps, "With Next",
                self.transOutUseOther, self.setTransOutUseOther, transOuts,
                self.transOutName, lambda: self.setTransOut(self.getTransOut()),
            )
        return self.transitionMenu

    def getPrevImage(self):
        prevIndex = (self.displayIndex - 1) % len(self.displayElements)
        if prevIndex != self.displayIndex:
            return self.displayElements[prevIndex].getImage(last=True)
        return None

    def getNextImage(self):
        nextIndex = (self.displayIndex + 1) % len(self.displayElements)
        if nextIndex != self.displayIndex:
            return self.displayElements[nextIndex].getImage(first=True)
        return None

    def getImageMenu(self, menu):
        if self.imageMenu is None:
            self.imageMenu = Menu(menu)
            self._addScalingSubmenu(
                self.imageMenu, "Replace Image", lambda **kwargs: self.replaceImage(**kwargs)
            )

            self.imageMenu.add_command(label="Export Image", command=self.exportImage)
            self.imageMenu.add_separator()
            self.imageMenu.add_command(
                label="Enable Edit Mode",
                command=self.toggleEditMode,
                accelerator="CTRL-E",
            )
            self.imageMenu.add_separator()
            toolCount = 0
            self.imageMenu.add_radiobutton(
                label="Select",
                variable=self.toolIndex,
                value=toolCount,
                state="disabled",
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Point",
                variable=self.toolIndex,
                value=toolCount,
                state="disabled",
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Erase",
                variable=self.toolIndex,
                value=toolCount,
                state="disabled",
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Line", variable=self.toolIndex, value=toolCount, state="disabled"
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Box", variable=self.toolIndex, value=toolCount, state="disabled"
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Filled Box",
                variable=self.toolIndex,
                value=toolCount,
                state="disabled",
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Circle",
                variable=self.toolIndex,
                value=toolCount,
                state="disabled",
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Filled Cirlce",
                variable=self.toolIndex,
                value=toolCount,
                state="disabled",
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Paint Fill",
                variable=self.toolIndex,
                value=toolCount,
                state="disabled",
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Brighten Pixel",
                variable=self.toolIndex,
                value=toolCount,
                state="disabled",
            )
            toolCount += 1
            self.imageMenu.add_radiobutton(
                label="Darken Pixel",
                variable=self.toolIndex,
                value=toolCount,
                state="disabled",
            )
            self.imageMenu.add_separator()
            self.imageMenu.add_command(
                label="Shift Up",
                command=lambda: self.shift_image(0, 1),
                state="disabled",
                accelerator="UP",
            )
            self.imageMenu.add_command(
                label="Shift Down",
                command=lambda: self.shift_image(0, -1),
                state="disabled",
                accelerator="DOWN",
            )
            self.imageMenu.add_command(
                label="Shift Right",
                command=lambda: self.shift_image(-1, 0),
                state="disabled",
                accelerator="RIGHT",
            )
            self.imageMenu.add_command(
                label="Shift Left",
                command=lambda: self.shift_image(1, 0),
                state="disabled",
                accelerator="LEFT",
            )
            self.imageMenu.add_separator()
            self.imageMenu.add_command(
                label="Rotate Clockwise",
                command=lambda: self.rotateImage(-90),
                state="disabled",
            )
            self.imageMenu.add_command(
                label="Rotate Counter Clockwise",
                command=lambda: self.rotateImage(90),
                state="disabled",
            )
            self.imageMenu.add_command(
                label="Rotate Angle",
                command=self.queryRotation,
                state="disabled",
            )
            self.imageMenu.add_separator()
            self.imageMenu.add_command(
                label="Flip Veritcal -",
                command=self.flipImageVertically,
                state="disabled",
                underline=5,
            )
            self.imageMenu.add_command(
                label="Flip Horizontal |",
                command=self.flipImageHorizontally,
                state="disabled",
                underline=5,
            )
            self.imageMenu.add_separator()
            self.imageMenu.add_command(
                label="Brighten Image",
                command=lambda: self.adjustImageColor(1.1),
                state="disabled",
            )
            self.imageMenu.add_command(
                label="Darken Image",
                command=lambda: self.adjustImageColor(0.9),
                state="disabled",
            )
            self.imageMenu.add_command(
                label="Sharpen Image",
                command=self.sharpenImage,
                state="disabled",
            )
            self.imageMenu.add_command(
                label="Blur Image", command=self.smoothImage, state="disabled"
            )
            self.imageMenu.add_separator()
            self.imageMenu.add_command(
                label="Clear Image", command=self.clearImage, state="disabled"
            )

        return self.imageMenu

    def _queryNumericProperty(self, setter, value, **options):
        dialog = NumberDialog(
            self.root, value, **options
        )
        if dialog.value is not None:
            setter(dialog.value)

    def queryRepeatCnt(self):
        self._queryNumericProperty(
            self.setRepeatCnt,
            self.repeatCnt.get(),
            title="Set Number of Video Repeats",
            label="#:",
            from_=1,
            to=10,
        )

    def queryStartIndex(self):
        self._queryNumericProperty(
            self.setStartIndex,
            self.startIndex.get(),
            title="Set Video Start Index",
            label="Index:",
            from_=0,
            to=self.stopIndex.get(),
        )

    def queryStopIndex(self):
        self._queryNumericProperty(
            self.setStopIndex,
            self.stopIndex.get(),
            title="Set Video Stop Index",
            label="Index:",
            from_=self.startIndex.get(),
            to=self.maxIndex.get(),
        )

    def _queryCrop(self, setter, current, opposite, dimension, title, label):
        maximum = max(0, dimension.get() - 1 - max(0, opposite.get()))
        self._queryNumericProperty(
            setter, min(max(0, current.get()), maximum),
            title=title, label=label, from_=0, to=maximum,
        )

    def queryCropTop(self):
        self._queryCrop(self.setCropTop, self.cropTop, self.cropBottom,
                        self.cropHeight, "Crop Top Pixels", "Pixel:")

    def queryCropBottom(self):
        self._queryCrop(self.setCropBottom, self.cropBottom, self.cropTop,
                        self.cropHeight, "Crop Bottom Pixels", "Pixels:")

    def queryCropLeft(self):
        self._queryCrop(self.setCropLeft, self.cropLeft, self.cropRight,
                        self.cropWidth, "Crop Left Pixels", "Pixels:")

    def queryCropRight(self):
        self._queryCrop(self.setCropRight, self.cropRight, self.cropLeft,
                        self.cropWidth, "Crop Right Pixels", "Pixel:")

    def convertVideoToImages(self):
        de = self.displayElements[self.displayIndex]
        if isinstance(de, VideoDisplayElement):
            insertIndex = self.displayIndex + 1
            for image, _bbox in de.convertVideoToImages():
                self.displayElements.insert(
                    insertIndex,
                    ImageDisplayElement(
                        data=image,
                        duration=de.duration,
                        foregroundColor=de.topColor,
                        backgroundColor=de.bottomColor,
                    ),
                )
                insertIndex += 1
            self.setDisplayElement(self.displayIndex)

    def getVideoMenu(self, menu):
        if self.videoMenu is None:
            self.videoMenu = Menu(menu)

            self.videoMenu.add_command(
                label="Repeat Count: %d" % self.repeatCnt.get(),
                command=self.queryRepeatCnt,
            )
            self.videoMenu.add_command(
                label="Start Index: %d" % self.startIndex.get(),
                command=self.queryStartIndex,
            )
            self.videoMenu.add_command(
                label="Stop Index: %d" % self.stopIndex.get(),
                command=self.queryStopIndex,
            )
            self.videoMenu.add_command(
                label="Crop Top Pixels: %d" % self.cropTop.get(),
                command=self.queryCropTop,
            )
            self.videoMenu.add_command(
                label="Crop Bottom Pixels: %d" % self.cropBottom.get(),
                command=self.queryCropBottom,
            )
            self.videoMenu.add_command(
                label="Crop Left Pixels: %d" % self.cropLeft.get(),
                command=self.queryCropLeft,
            )
            self.videoMenu.add_command(
                label="Crop Right Pixels: %d" % self.cropRight.get(),
                command=self.queryCropRight,
            )
            self.videoMenu.add_command(
                label="Convert to Images",
                command=self.convertVideoToImages,
            )

        return self.videoMenu


def About():
    messagebox.showinfo("About", "Holiday Display")
