#! /usr/bin/env python3
# pylint: disable=no-member
import copy
import fnmatch
import math
import os
import re
import shutil
import signal
import socket
import sys
import time
from datetime import datetime, timedelta
from subprocess import call
from tkinter import (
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
    asksaveasfile,
    asksaveasfilename,
)

import pushover
import pytz
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageTk

from color import colorString, colorTuple, contrastColor, hsvPaletteColor
from dialog import NumberDialog, TextDialog
from element import (
    ImageDisplayElement,
    TestDisplayElement,
    TextDisplayElement,
    VideoDisplayElement,
)
from global_vars import Vars
from list_button_box import ListButtonBox
from load_hol_json import load_hol_json
from print_exception import print_exception
from shift_image import shift_image
from transition import (
    Transition,
    transIns,
    transOuts,
)

PUSHOVER_APP_TOKEN=os.environ["PUSHOVER_APP_TOKEN"]

def basenameNoExt(path):
    return os.path.splitext(os.path.basename(path))[0]


def pause(func):
    def paused(*args, **kwargs):
        s = args[0]
        saveAnimate = s.animate
        s.setAnimation(False)
        retVal = func(*args, **kwargs)
        s.setAnimation(saveAnimate)
        return retVal

    return paused


def updateUndoMenu(func):
    def updateUndo(*args, **kwargs):
        try:
            s = args[0]

            func(*args, **kwargs)

            if s.undoParentMenu is not None:
                if s.undosIndex > 0:
                    s.undoParentMenu.entryconfigure(1, state="normal")
                else:
                    s.undoParentMenu.entryconfigure(1, state="disabled")

                if s.undosIndex != len(s.undos) - 1:
                    s.undoParentMenu.entryconfigure(2, state="normal")
                else:
                    s.undoParentMenu.entryconfigure(2, state="disabled")
        except:
            print_exception()

    return updateUndo


def undoable(func):
    def saveUndo(*args, **kwargs):
        s = args[0]
        preIndex = None
        preDE = None
        if not s.inSaveUndo:
            s.inSaveUndo = True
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
                        de = copy.deepcopy(s.displayElements[s.displayIndex])
                        s.appendUndo((index, undoType, de))
            except:
                print_exception()

            s.inSaveUndo = False
            s.cancelUndo = False
        else:
            func(*args, **kwargs)

    return saveUndo


def editable(func):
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
    def withNoEditMode(*args, **kwargs):
        s = args[0]

        # temporarily turn off edit mode
        (editMode, s.editMode) = (s.editMode, False)

        func(*args, **kwargs)

        # need to repaint if in edit mode
        if editMode and s.displayElements[s.displayIndex].display(s) is None:
            s.displayElements[s.displayIndex].stepAnimationForward()
            s.paint()

        # restore edit mode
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
        self.newImageParentMenu = None
        self.newVideoParentMenu = None
        self.addTextParentMenu = None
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
        self.fontParentMenu = None
        self.setTextParentMenu = None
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
        self.transInIndex = IntVar()
        self.transInIndex.set(0)
        self.transInUseOther = BooleanVar()
        self.transInUseOther.set(False)
        self.transOutSave = None
        self.transOutIndex = IntVar()
        self.transOutIndex.set(0)
        self.transOutUseOther = BooleanVar()
        self.transOutUseOther.set(False)
        self.duration = 1  # milliseconds
        self.transInDuration = 1  # milliseconds
        self.transOutDuration = 1  # milliseconds
        self.transInSteps = self.numPixelsX
        self.transOutSteps = self.numPixelsX
        self.animate = animate
        self.fullscreen = fullscreen
        self.autoSunSetRise = autoSunSetRise
        self.lastSunSetRiseGet = None
        self.sunriseHour = 0
        self.sunriseMinute = 0
        self.sunsetHour = 23
        self.sunsetMinute = 59
        self.debugSunSetRise = datetime.now() - timedelta(minutes=1)

        self.seasons = seasons
        self.syncer = syncer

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
        self._ALL = "handles"
        self.root = root
        self.root.title("Holiday Display")

        self.blankMenu = Menu(root)
        self.menu = Menu(root)

        self.startGridX = None
        self.endGridX = None
        self.startGridY = None
        self.endGridY = None

        self.saveImage = None

        self.fontText = ""

        self.grabFromPaletteHValue = None
        self.grabFromPaletteSRange = None
        self.grabFromPaletteVRange = None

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
            background=self.backgroundColor,
        )
        self.canvas.pack(side=TOP, fill=BOTH, expand=YES)
        self.canvas.bind("<Button 1>", self.mouseClick)
        self.canvas.bind("<B1-Motion>", self.mouseDragged)
        self.canvas.bind("<ButtonRelease 1>", self.mouseReleased)
        pw.add(self.editFrame, stretch="always")

        frame = Frame(root)
        self.listbox = ListButtonBox(frame, width=self.width, height=self.height)
        frame.pack(side=RIGHT, fill=BOTH, expand=YES)
        pw.add(frame, stretch="always")

        i = 0
        self.setDisplayElement(i)

        self.updateListBox()

        self.canvas.bind("<Configure>", self.resize)

        self.clearUndos()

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
        self.addNewImageMenu(editmenu)
        self.addAddImageMenu(editmenu)
        editmenu.add_separator()
        self.addNewVideoMenu(editmenu)
        editmenu.add_separator()
        self.addDeleteMenu(editmenu)
        editmenu.add_separator()
        self.addMoveUpMenu(editmenu)
        self.addMoveDownMenu(editmenu)

        textmenu = Menu(self.menu)
        self.addSetTextMenu(textmenu)
        self.addAntiAliasingMenu(textmenu)
        self.addFontMenus(textmenu)
        self.addAdjYTextMenu(textmenu)
        self.addAdjHeightTextMenu(textmenu)

        self.menu.add_cascade(label="Text", menu=textmenu)
        self.menu.add_cascade(label="Image", menu=self.getImageMenu(self.menu))
        self.menu.add_cascade(label="Video", menu=self.getVideoMenu(self.menu))

        self.menu.entryconfigure(3, state="disabled")
        self.menu.entryconfigure(4, state="disabled")
        self.menu.entryconfigure(5, state="disabled")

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

        if self.fullscreen:
            self.menuShown = False
            root.config(menu=self.blankMenu)
            self.root.config(cursor="none")
        else:
            self.menuShown = True
            root.config(menu=self.menu)
            self.root.config(cursor="")

        # Create NeoPixel object with appropriate configuration.
        # self.strip = Adafruit_NeoPixel(self.numLights, LED_PIN, LED_FREQ_HZ, LED_DMA, LED_INVERT, LED_BRIGHTNESS)
        # Intialize the library (must be called once before other functions).
        # self.strip.begin()
        # self.clearGrid()

        signal.signal(signal.SIGTERM, self.quit)
        signal.signal(signal.SIGINT, self.quit)
        signal.signal(signal.SIGQUIT, self.quit)
        signal.signal(signal.SIGUSR1, self.signalAnimateToggle)
        signal.signal(signal.SIGUSR2, self.signalAnimateToggle)

    def signalAnimateToggle(self, signum=0, frame=None):  # pylint: disable=unused-argument
        self.toggleAnimation()

    def quit(self, signum=0, frame=None):  # pylint: disable=unused-argument
        # self.clearGrid()
        if self.syncer:
            self.syncer.stop()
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

    # def clearGrid(self):
    #     for l in range (self.numLights):
    #        self.strip.setPixelColor(l, Color(0,0,0))
    #     self.strip.show()

    def mouseToGrid(self, event):
        # width=float(self.canvas.winfo_width())
        # height=float(self.canvas.winfo_height())
        # stepX=width/self.numPixelsX
        # stepY=height/self.numPixelsY
        # return (int(event.x/stepX),int(event.y/stepY))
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
                    self.toolAdjustPoint(self.endGridX, self.endGridY, 1, 1)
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
        def func(data):
            pixels = data.load()
            pixels[x, y] = colorTuple(color)

        self.applyToCurrentDisplayElement(func)

    def toolAdjustPoint(self, x, y, adj):
        def func(data):
            pixels = data.load()
            pixels[x, y] = colorTuple(
                tuple([int(min(c * adj, 255)) for c in pixels[x, y]])
            )

        self.applyToCurrentDisplayElement(func)

    def toolSelection(self, x1, y1, x2, y2, done=False):  # pylint: disable=unused-argument
        def func(data):  # pylint: disable=unused-argument
            pass

        self.applyToCurrentDisplayElement(func)

    def toolLine(self, x1, y1, x2, y2, done=False):
        if self.saveImage:
            self.image = self.saveImage.copy()
            self.image.load()

            def func(data):
                draw = ImageDraw.Draw(data)
                draw.line((x1, y1, x2, y2), fill=self.getForegroundColor(), width=1)

            self.applyToCurrentDisplayElement(func, done=done)

    def toolBox(self, x1, y1, x2, y2, filled=False, done=False):
        self.image = self.saveImage.copy()
        self.image.load()

        def func(data):
            draw = ImageDraw.Draw(data)
            if filled:
                draw.rectangle(
                    (x1, y1, x2, y2),
                    outline=self.getForegroundColor(),
                    fill=self.getBackgroundColor(),
                )
            else:
                draw.rectangle((x1, y1, x2, y2), outline=self.getForegroundColor())

        self.applyToCurrentDisplayElement(func, done=done)

    def toolCircle(self, x1, y1, x2, y2, filled=False, done=False):
        (x1, x2, y1, y2) = (min(x1, x2), max(x1, x2), min(y1, y2), max(y1, y2))
        self.image = self.saveImage.copy()
        self.image.load()

        def func(data):
            draw = ImageDraw.Draw(data)
            if filled:
                draw.ellipse(
                    (x1, y1, x2, y2),
                    outline=colorTuple(self.getForegroundColor()),
                    fill=colorTuple(self.getBackgroundColor()),
                )
            else:
                draw.ellipse(
                    (x1, y1, x2, y2), outline=colorTuple(self.getForegroundColor())
                )

        self.applyToCurrentDisplayElement(func, done=done)

    def fill(self, image, x, y):
        color = colorTuple(self.getForegroundColor())
        pixels = image.load()
        source = pixels[x, y]
        toCheck = set()
        toCheck.add((x, y))
        checked = set()
        checked.add((x, y))
        while len(toCheck) > 0:
            x, y = toCheck.pop()
            try:
                pixels[x, y] = color
                for x_offset in -1, 0, 1:
                    x_offset += x
                    for y_offset in -1, 0, 1:
                        y_offset += y
                        if (x_offset, y_offset) not in checked:
                            checked.add((x_offset, y_offset))
                            try:
                                if pixels[x_offset, y_offset] == source:
                                    toCheck.add((x_offset, y_offset))
                            except:
                                pass
            except:
                pass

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
                topX, topY, botX, botY = (0, 0, width, height)
                if iw < width:
                    delta = (width - iw) // 2
                    topX += delta
                    botX = iw + topX
                if ih < height:
                    delta = (height - ih) // 2
                    topY += delta
                    botY = ih + topY
                bb = tuple(int(x) for x in (topX, topY, botX, botY))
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

            try:
                if isinstance(displayElement, VideoDisplayElement):
                    self.menu.entryconfigure(
                        5,
                        label=f"Video ({displayElement.currentRepeat + 1}: {int(max(0, displayElement.curIndex - displayElement.startIndex))} of {displayElement.stopIndex - displayElement.startIndex})",
                    )
                else:
                    self.menu.entryconfigure(5, label="Video")
            except:
                pass

            # do not redraw image if not animating and in edit mode
            if force or not self.editMode or self.animate:
                if not (self.syncer) or not (self.syncer.syncing()):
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

                if self.image is None:
                    if self.animate:
                        if self.syncer and not self.syncer.syncing():
                            self.syncer.sync()

                        if not (self.syncer) or self.syncer.synced():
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

            if self.image is not None:
                if self.duration != displayElement.getDuration():
                    self.duration = displayElement.getDuration()
                self.photoImage = ImageTk.PhotoImage(self.image)

                # self.canvas.delete(self._ALL)
                self.canvas.delete(ALL)
                self.canvas.create_image(0, 0, anchor=NW, image=self.photoImage)

    def poll(self):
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

        if self.seasons is not None:
            now = datetime.now()
            # set the season file at noon

            diff = now - Vars.START_TIMESTAMP
            if diff.days >= Vars.REBOOT_DAYS and now.hour == Vars.REBOOT_HOUR:
                # only reboot if running on a raspberry pi
                u = os.uname()
                if (
                    u.release.find("rpi") >= 0
                    and u.version.find("Debian") >= 0
                    and u.machine.find("arch") >= 0
                    and PUSHOVER_APP_TOKEN
                ):
                    pushover.pushMessage(
                        f"{socket.gethostname()} Rebooting since up for {Vars.REBOOT_DAYS} days",
                        app_token=PUSHOVER_APP_TOKEN,
                    )
                    call(["sudo", "reboot"])
            elif now.hour == 12 and now.minute <= 1:
                # get the proper .hol file for today and season
                seasonsFileName = self.seasons.get_file_name()

                if self.syncer:
                    seasonsFileName = self.syncer.filename(seasonsFileName)

                diff = Vars.START_TIMESTAMP - datetime.fromtimestamp(
                    os.path.getmtime(seasonsFileName)
                )
                if seasonsFileName != self.lastFileOpened or diff.total_seconds() < 0:
                    holidays=re.sub(r'\\n\s+',r'\\n',re.sub(r'^\s+','',re.sub(r':\s+\S+/', ': ',self.seasons.print(start=datetime.now(),num=5)), flags=re.MULTILINE))

                    if PUSHOVER_APP_TOKEN:
                        pushover.pushMessage(
                            (
                                f"{socket.gethostname()} Loading Seasons File at noon\n"
                                f"{holidays}"
                            ),
                            app_token=PUSHOVER_APP_TOKEN,
                        )
                    self.openFile(seasonsFileName)
            else:
                try:
                    # first see if the script has changed
                    diff = Vars.START_TIMESTAMP - datetime.fromtimestamp(
                        os.path.getmtime(sys.argv[0])
                    )
                    if diff.total_seconds() < 0:
                        if PUSHOVER_APP_TOKEN:
                            pushover.pushMessage(
                                f"{socket.gethostname()} Restarting since script has changed",
                                app_token=PUSHOVER_APP_TOKEN,
                            )
                        os.execv(sys.executable, [sys.executable] + sys.argv)
                        # call(["sudo", "reboot"])

                    # second see if the seasons.json is new
                    diff = Vars.START_TIMESTAMP - datetime.fromtimestamp(
                        os.path.getmtime(self.seasons.full_season_path)
                    )
                    if diff.total_seconds() < 0:
                        if PUSHOVER_APP_TOKEN:
                            pushover.pushMessage(
                                f"{socket.gethostname()} Restarting since season.json has changed",
                                app_token=PUSHOVER_APP_TOKEN,
                            )
                        os.execv(sys.executable, [sys.executable] + sys.argv)
                        # call(["sudo", "reboot"])
                except:
                    print_exception()
                    try:
                        messagebox.showerror(
                            "Error",
                            "Restarting\n" + str(sys.exc_info()[1]),
                        )
                    except:
                        pass

        if self.debugSunSetRise <= datetime.now():
            self.debugSunSetRise = datetime.now() + timedelta(hours=6)

        now = time.time()
        if self.lastSunSetRiseGet is None or (now - self.lastSunSetRiseGet) > (
            24 * 60 * 60
        ):
            self.lastSunSetRiseGet = now
            # response = urllib2.urlopen('http://api.wunderground.com/api/ae2fbe4daf0195cb/astronomy/q/US/CO/Denver.json')
            # response = urllib2.urlopen('https://api.sunrise-sunset.org/json?lat=39.5481&lng=-104.9739&date=today&formatted=0')
            # esponse = urllib.request.urlopen('http://api.openweathermap.org/data/2.5/weather?q=Denver&appid=39d08129dfb9667dbdd4345909844c23&units=imperial', timeout=10)
            response = requests.get(
                "https://api.openweathermap.org/data/3.0/onecall?lat=39.5497243&lon=-104.9695655&exclude=hourly,daily,minutely&appid=39d08129dfb9667dbdd4345909844c23",
                timeout=10,
            )
            jsonObj = response.json()

            sunrise = (
                pytz.timezone("UTC")
                .localize(datetime.fromtimestamp(int(jsonObj["current"]["sunrise"])))
                .timetuple()
            )
            sunset = (
                pytz.timezone("UTC")
                .localize(datetime.fromtimestamp(int(jsonObj["current"]["sunset"])))
                .timetuple()
            )
            # sunsetStr = jsonObj['results']['sunset']
            # sunsetStr=re.sub(r'\+00:00$', 'UTC',sunsetStr)
            # sunset=datetime.strptime(sunsetStr,"%Y-%m-%dT%H:%M:%S%Z")
            # sunset=sunset.replace(tzinfo=pytz.utc)
            # sunset=sunset.astimezone(pytz.timezone('US/Mountain'))
            self.sunsetHour = sunset[3]
            self.sunsetMinute = sunset[4]

            # sunriseStr = jsonObj['results']['sunrise']
            # sunriseStr=re.sub(r'\+00:00$', 'UTC',sunriseStr)
            # sunrise=datetime.strptime(sunriseStr,"%Y-%m-%dT%H:%M:%S%Z")
            # sunrise=sunrise.replace(tzinfo=pytz.utc)
            # sunrise=sunrise.astimezone(pytz.timezone('US/Mountain'))
            self.sunriseHour = sunrise[3]
            self.sunriseMinute = sunrise[4]

        now = datetime.now()
        hour = now.hour
        minute = now.minute

        if self.autoSunSetRise:
            animate = (
                hour > self.sunsetHour
                or (hour == self.sunsetHour and minute >= self.sunsetMinute)
            ) or (
                hour < self.sunriseHour
                or (hour == self.sunriseHour and minute <= self.sunriseMinute)
            )
            if animate != self.animate:
                holidays=re.sub(r'\\n\s+',r'\\n',re.sub(r'^\s+','',re.sub(r':\s+\S+/', ': ',self.seasons.print(start=datetime.now(),num=5)), flags=re.MULTILINE))
                if PUSHOVER_APP_TOKEN:
                    pushover.pushMessage(
                        (
                            f"{socket.gethostname()} Animate={animate}\n"
                            f"{holidays}"
                        ),
                        app_token=PUSHOVER_APP_TOKEN,
                    )
                self.setAnimation(animate)

            # if not self.animate:
            #     self.clearGrid()

    @updateUndoMenu
    def clearUndos(self):
        self.undos = []
        self.undosIndex = -1
        self.appendUndo(
            (
                self.displayIndex,
                Vars.UNDO_CHANGE,
                copy.deepcopy(self.displayElements[self.displayIndex]),
            )
        )

    @updateUndoMenu
    def appendUndo(self, undo):
        if self.undosIndex != len(self.undos) - 1:
            del self.undos[self.undosIndex + 1 :]

        if undo[1] == Vars.UNDO_MOVE:
            self.undos.append(undo)
            self.undos.append(
                (
                    self.displayIndex,
                    Vars.UNDO_CHANGE,
                    copy.deepcopy(self.displayElements[self.displayIndex]),
                )
            )
            self.undosIndex += 1
        elif undo[1] == Vars.UNDO_DELETE:
            self.undos.append(undo)
            self.undos.append(
                (
                    self.displayIndex,
                    Vars.UNDO_CHANGE,
                    copy.deepcopy(self.displayElements[self.displayIndex]),
                )
            )
            self.undosIndex += 1
        elif undo[1] == Vars.UNDO_INSERT:
            self.undos.append(undo)
            self.undos.append((undo[0], Vars.UNDO_CHANGE, undo[2]))
            self.undosIndex += 1
        else:
            self.undos.append(undo)

        if len(self.undos) > Vars.UNDO_MAX_NUM:
            del self.undos[0]
        else:
            self.undosIndex += 1

    @pause
    @updateUndoMenu
    def undo(self):
        self.undosIndex -= 1
        if self.undosIndex >= len(self.undos):
            self.undosIndex = len(self.undos) - 1
        else:
            self.__do(do_type="REDO")

    def __do(self, do_type="UNDO"):
        (index, undoDo_Type, deOrIndex) = self.undos[self.undosIndex]
        if undoDo_Type == Vars.UNDO_CHANGE:
            self.displayElements[index] = copy.deepcopy(deOrIndex)
            self.setDisplayElement(index)
        elif undoDo_Type == Vars.UNDO_MOVE:
            (newIndex, oldIndex) = (index, deOrIndex)
            self.displayElements[newIndex], self.displayElements[oldIndex] = (
                self.displayElements[oldIndex],
                self.displayElements[newIndex],
            )
            if do_type == "UNDO":
                self.setDisplayElement(newIndex)
                self.undosIndex -= 1
            else:
                self.setDisplayElement(oldIndex)
                self.undosIndex += 1
        elif undoDo_Type == Vars.UNDO_DELETE:
            if do_type == "UNDO":
                self.displayElements.insert(index, copy.deepcopy(deOrIndex))
                self.setDisplayElement(index)
                self.undosIndex -= 1
            else:
                del self.displayElements[index]
                self.setDisplayElement(index)
                self.undosIndex += 1
        elif undoDo_Type == Vars.UNDO_INSERT:
            if do_type == "UNDO":
                del self.displayElements[index]
                self.setDisplayElement(index - 1)
                self.undosIndex -= 1
            else:
                self.displayElements.insert(index, copy.deepcopy(deOrIndex))
                self.setDisplayElement(index)
                self.undosIndex += 1

    @pause
    @updateUndoMenu
    def redo(self):
        self.undosIndex += 1
        if self.undosIndex >= 0:
            self.__do(do_type="UNDO")
        else:
            self.undosIndex = 0

    def openFile(self, fileToOpen, replaceOrMerge=Vars.REPLACE):
        if isinstance(fileToOpen, str):
            if os.path.exists(fileToOpen):
                fileToOpen = open(fileToOpen, "rb")  # pylint: disable=consider-using-with
            else:
                self.lastFileOpened = fileToOpen
                fileToOpen = None
        if fileToOpen is not None:
            displayElements = load_hol_json(fileToOpen)
            if replaceOrMerge == Vars.REPLACE:
                self.displayElements = displayElements
            else:
                self.displayElements.extend(displayElements)

            # reset everything
            for de in self.displayElements:
                de.reset()
            self.setDisplayElement(0)
            if replaceOrMerge == Vars.REPLACE:
                self.file = fileToOpen
            self.clearUndos()
            self.lastFileOpened = fileToOpen.name
            fileToOpen.close()

    def open(self, replaceOrMerge=Vars.REPLACE):
        options = {}
        options["mode"] = "rb"
        options["defaultextension"] = ".hol"
        options["filetypes"] = [("holiday files", ".hol"), ("all files", ".*")]
        if self.file is not None:
            options["initialfile"] = os.path.basename(self.file.name)
            options["initialdir"] = os.path.dirname(self.file.name)

        if replaceOrMerge == Vars.MERGE:
            options["title"] = "Merge"

        fileToOpen = askopenfile(**options)
        self.openFile(fileToOpen, replaceOrMerge)

    def addOpenMenu(self, menu):
        if self.openParentMenu is None:
            self.openParentMenu = menu
            menu.add_command(
                label="Open",
                command=lambda: self.open(replaceOrMerge=Vars.REPLACE),
                accelerator="CTRL-O",
            )

    def addMergeMenu(self, menu):
        if self.mergeParentMenu is None:
            self.mergeParentMenu = menu
            menu.add_command(
                label="Merge",
                command=lambda: self.open(replaceOrMerge=Vars.MERGE),
                accelerator="CTRL-M",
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
            line = importToOpen.readline()
            while line:
                line = re.sub("^\\s*$", "", re.sub("\\s*#.*$", "", line))
                if line:
                    fields = line.strip().split(":")
                    if fields[0].lower() == "txt":
                        fore = fields[1]
                        if len(fore) > 6:
                            fore = int(fore)
                        else:
                            fore = int(fore, 16)
                        back = fields[2]
                        if len(back) > 6:
                            back = int(back)
                        else:
                            back = int(back, 16)
                        self.displayElements.append(
                            TextDisplayElement(
                                data=fields[4],
                                duration=int(fields[3]),
                                foregroundColor="#%0.6X" % fore,
                                backgroundColor="#%0.6X" % back,
                                antiAliasing=self.fontAntiAliasing.get(),
                                fontPath=Vars.fonts[self.fontIndex.get()],
                                transIn=copy.deepcopy(transIns[0]),
                                transOut=copy.deepcopy(transOuts[0]),
                            )
                        )
                        self.removeTest()
                        self.setDisplayElement(len(self.displayElements) - 1)
                    elif fields[0].lower() == "snow":
                        image = Image.new("RGB", (self.width, self.height), "#000000")
                        try:
                            fileName = fields[3]
                            if not os.path.isfile(fileName):
                                dirname = os.path.dirname(importToOpen.name)
                                if os.path.isfile("%s/%s" % (dirname, fileName)):
                                    fileName = "%s/%s" % (dirname, fileName)
                            insertImage = Image.open(fileName).convert("RGB")
                            iw, ih = insertImage.size

                            # insertImage should be resized so that it
                            # is not larger than self.image
                            (w, h) = self.image.size
                            tries = 0
                            while tries < 3 and (iw > w or ih > h):
                                if iw > w:
                                    insertImage = insertImage.resize(
                                        (w, ih * w // iw), Image.BICUBIC
                                    )

                                if insertImage.size[1] > h:
                                    insertImage = insertImage.resize(
                                        (iw * h // ih, h), Image.BICUBIC
                                    )

                                iw, ih = insertImage.size
                                tries += 1

                            insertImage.load()
                            iw, ih = insertImage.size
                            topX, topY, botX, botY = (0, 0, w, h)
                            if iw < w:
                                delta = (w - iw) // 2
                                topX += delta
                                botX = iw + topX
                            if ih < h:
                                delta = (h - ih) // 2
                                topY += delta
                                botY = ih + topY

                            image.paste(insertImage, (topX, topY, botX, botY))

                            self.displayElements.append(
                                ImageDisplayElement(
                                    data=image.copy(),
                                    duration=int(fields[2]),
                                    foregroundColor="#FFFFFF",
                                    backgroundColor="#000000",
                                    transIn=copy.deepcopy(transIns[0]),
                                    transOut=copy.deepcopy(transOuts[0]),
                                )
                            )
                            self.removeTest()
                            self.setDisplayElement(len(self.displayElements) - 1)

                        except:
                            print_exception()
                            messagebox.showerror(
                                "Error",
                                "Problem Loading Image\n" + str(sys.exc_info()[1]),
                            )
                    elif re.match("^\\s*\\d+\\s*$", fields[0]):
                        image = Image.new("RGB", (self.width, self.height), "#000000")
                        try:
                            fileName = fields[1]
                            if not os.path.isfile(fileName):
                                dirname = os.path.dirname(importToOpen.name)
                                if os.path.isfile("%s/%s" % (dirname, fileName)):
                                    fileName = "%s/%s" % (dirname, fileName)
                            insertImage = Image.open(fileName).convert("RGB")
                            iw, ih = insertImage.size

                            # insertImage should be resized so that it
                            # is not larger than self.image
                            (w, h) = self.image.size
                            tries = 0
                            while tries < 3 and (iw > w or ih > h):
                                if iw > w:
                                    insertImage = insertImage.resize(
                                        (w, ih * w // iw), Image.BICUBIC
                                    )

                                if insertImage.size[1] > h:
                                    insertImage = insertImage.resize(
                                        (iw * h // ih, h), Image.BICUBIC
                                    )

                                iw, ih = insertImage.size
                                tries += 1

                            insertImage.load()
                            iw, ih = insertImage.size
                            topX, topY, botX, botY = (0, 0, w, h)
                            if iw < w:
                                delta = (w - iw) // 2
                                topX += delta
                                botX = iw + topX
                            if ih < h:
                                delta = (h - ih) // 2
                                topY += delta
                                botY = ih + topY

                            image.paste(insertImage, (topX, topY, botX, botY))

                            self.displayElements.append(
                                ImageDisplayElement(
                                    data=image.copy(),
                                    duration=int(fields[0]),
                                    foregroundColor="#FFFFFF",
                                    backgroundColor="#000000",
                                    transIn=copy.deepcopy(transIns[0]),
                                    transOut=copy.deepcopy(transOuts[0]),
                                )
                            )
                            self.removeTest()
                            self.setDisplayElement(len(self.displayElements) - 1)

                        except:
                            print_exception()
                            messagebox.showerror(
                                "Error",
                                "Problem Loading Image\n" + str(sys.exc_info()[1]),
                            )
                line = importToOpen.readline()
            self.setDisplayElement(0)
            importToOpen.close()

    def addImportMenu(self, menu):
        if self.importParentMenu is None:
            self.importParentMenu = menu
            menu.add_command(
                label="Import", command=self.importFile, accelerator="CTRL-I"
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
                        basenameNoExt(self.file.name),
                        idx + 1,
                    )
                    dup = "a"
                    while os.path.exists(fn):
                        fn = "%s/%s.%d%s.png" % (
                            exportDirName,
                            basenameNoExt(self.file.name),
                            idx + 1,
                            dup,
                        )
                        dup = chr(ord(dup) + 1)
                        if ord(dup) > ord("z"):
                            dup = "A"
                        elif ord(dup) == ord("["):
                            break
                    displayElement.getImage().save(fn)

    def addExportImagesMenu(self, menu):
        if self.exportImagesParentMenu is None:
            self.exportImagesParentMenu = menu
            menu.add_command(label="Export Images", command=self.exportImages)

    def saveAs(self):
        options = {}
        options["mode"] = "wb"
        options["defaultextension"] = ".hol"
        options["filetypes"] = [("holiday files", ".hol"), ("all files", ".*")]
        if self.file is not None:
            options["initialfile"] = os.path.basename(
                re.sub(r"\.led", ".hol", self.file.name)
            )
            options["initialdir"] = os.path.dirname(self.file.name)
        fileToSave = asksaveasfile(**options)
        if fileToSave is not None:
            self.file = fileToSave
            self.dumpJson()

    def removeTest(self):
        try:
            if len(self.displayElements) > 1 and isinstance(
                self.displayElements[0], TestDisplayElement
            ):
                del self.displayElements[0]
        except:
            pass

    @noEditMode
    def dumpJson(self):
        self.removeTest()
        self.file.write("[\n".encode("utf-8"))
        first = True
        for de in self.displayElements:
            if not first:
                self.file.write(",\n".encode("utf-8"))
            else:
                first = False
            de.dumpJson(self.file)
        self.file.write("\n]\n".encode("utf-8"))
        self.file.close()

    def save(self):
        if self.file is not None:
            if self.file.closed or self.file.mode == "r":
                shutil.copyfile(self.file.name, "%s.bak" % (self.file.name,))
                self.file = open(self.file.name, "wb")  # pylint: disable=consider-using-with
            self.dumpJson()
        else:
            self.saveAs()

    def addSaveMenu(self, menu):
        if self.saveParentMenu is None:
            self.saveParentMenu = menu
            menu.add_command(label="Save", command=self.save, accelerator="CTRL-S")

    def addSaveAsMenu(self, menu):
        if self.saveAsParentMenu is None:
            self.saveAsParentMenu = menu
            menu.add_command(label="Save As", command=self.saveAs, accelerator="ALT-S")

    @pause
    @undoable
    def addText(self, query=False):
        self.displayElements.append(
            TextDisplayElement(
                data=self.fontText,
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

    def addUndoMenu(self, menu):
        if self.undoParentMenu is None:
            self.undoParentMenu = menu
            menu.add_command(label="Undo", command=self.undo, accelerator="CTRL-Z")

    def addRedoMenu(self, menu):
        if self.redoParentMenu is None:
            self.redoParentMenu = menu
            menu.add_command(label="Redo", command=self.redo, accelerator="CTRL-R")

    def addCutMenu(self, menu):
        if self.cutParentMenu is None:
            self.cutParentMenu = menu
            menu.add_command(
                label="Cut", command=lambda: self.copy(erase=True), accelerator="CTRL-X"
            )

    def addCopyMenu(self, menu):
        if self.copyParentMenu is None:
            self.copyParentMenu = menu
            menu.add_command(
                label="Copy",
                command=lambda: self.copy(erase=False),
                accelerator="CTRL-C",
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
        if self.pasteParentMenu is None:
            self.pasteParentMenu = menu
            menu.add_command(label="Paste", command=self.paste, accelerator="CTRL-V")

    @editable
    @undoable
    def paste(self, erase=False):  # pylint: disable=unused-argument
        (startSelectionX, _endSelectionX, startSelectionY, _endSelectionY) = (
            min(self.startSelectionX, self.endSelectionX),
            max(self.startSelectionX, self.endSelectionX),
            min(self.startSelectionY, self.endSelectionY),
            max(self.startSelectionY, self.endSelectionY),
        )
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
        if self.clearSelectionParentMenu is None:
            self.clearSelectionParentMenu = menu
            menu.add_command(
                label="Clear Selection",
                command=self.clearSelection,
                accelerator="ALT-A",
            )

    def clearSelection(self):
        self.selectionOn = False
        self.paint()

    def addSelectAllMenu(self, menu):
        if self.selectAllParentMenu is None:
            self.selectAllParentMenu = menu
            menu.add_command(
                label="Select All",
                command=self.selectAll,
                accelerator="CTRL-A",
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
        if self.newTextParentMenu is None:
            self.newTextParentMenu = menu
            menu.add_command(label="New Text", command=lambda: self.addText(query=True))

    def addAddTextMenu(self, menu):
        if self.addTextParentMenu is None:
            self.addTextParentMenu = menu
            menu.add_command(
                label="Add Text", command=lambda: self.addText(query=False)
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
                insertImage = Image.open(imageFileName).convert(
                    "RGB"
                )  # .resize((280,500), Image.BICUBIC)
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
                iw, ih = insertImage.size
                topX, topY, botX, botY = (0, 0, w, h)
                if iw < w:
                    delta = (w - iw) // 2
                    topX += delta
                    botX = iw + topX
                if ih < h:
                    delta = (h - ih) // 2
                    topY += delta
                    botY = ih + topY

                self.image.paste(insertImage, (topX, topY, botX, botY))
                return True, self.image, imageFileName
            except:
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

    def addNewImageMenu(self, menu):
        if self.newImageParentMenu is None:
            self.newImageParentMenu = menu

            addMenu = Menu(menu)
            menu.add_cascade(label="New Image", menu=addMenu)

            try:
                if Image.LANCZOS is not None:
                    addMenu.add_command(
                        label="Lanczos Scaling",
                        command=lambda: self.addImage(
                            query=True, sampling=Image.LANCZOS
                        ),
                    )
            except:
                pass

            try:
                if Image.BICUBIC is not None:
                    addMenu.add_command(
                        label="Bicubic Scaling",
                        command=lambda: self.addImage(
                            query=True, sampling=Image.BICUBIC
                        ),
                    )
            except:
                pass

            try:
                if Image.BILINEAR is not None:
                    addMenu.add_command(
                        label="Bilinear Scaling",
                        command=lambda: self.addImage(
                            query=True, sampling=Image.BILINEAR
                        ),
                    )
            except:
                pass

            try:
                if Image.NEAREST is not None:
                    addMenu.add_command(
                        label="Nearest Scaling",
                        command=lambda: self.addImage(
                            query=True, sampling=Image.NEAREST
                        ),
                    )
            except:
                pass

    def addAddImageMenu(self, menu):
        if self.addImageParentMenu is None:
            self.addImageParentMenu = menu
            menu.add_command(
                label="Add Image", command=lambda: self.addImage(query=False)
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
            except:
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

            addMenu = Menu(menu)
            menu.add_cascade(label="New Video", menu=addMenu)

            try:
                if Image.LANCZOS is not None:
                    addMenu.add_command(
                        label="Lanczos Scaling",
                        command=lambda: self.addVideo(sampling=Image.LANCZOS),
                    )
            except:
                pass

            try:
                if Image.BICUBIC is not None:
                    addMenu.add_command(
                        label="Bicubic Scaling",
                        command=lambda: self.addVideo(sampling=Image.BICUBIC),
                    )
            except:
                pass

            try:
                if Image.BILINEAR is not None:
                    addMenu.add_command(
                        label="Bilinear Scaling",
                        command=lambda: self.addVideo(sampling=Image.BILINEAR),
                    )
            except:
                pass

            try:
                if Image.NEAREST is not None:
                    addMenu.add_command(
                        label="Nearest Scaling",
                        command=lambda: self.addVideo(sampling=Image.NEAREST),
                    )
            except:
                pass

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
        del self.displayElements[self.displayIndex]
        if len(self.displayElements) == 0:
            self.displayElements.append(TestDisplayElement())
        self.displayIndex = max(self.displayIndex, len(self.displayElements))
        self.setDisplayElement(self.displayIndex)

    @pause
    def deleteAll(self):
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
        if 0 <= newIndex < len(self.displayElements):
            self.displayElements[newIndex], self.displayElements[oldIndex] = (
                self.displayElements[oldIndex],
                self.displayElements[newIndex],
            )
            self.setDisplayElement(newIndex)
        else:
            self.cancelUndo = True

    def addMoveUpMenu(self, menu):
        if self.moveUpParentMenu is None:
            self.moveUpParentMenu = menu
            menu.add_command(
                label="Move Up", command=lambda: self.move(-1), accelerator="CTRL-UP"
            )

    def addMoveDownMenu(self, menu):
        if self.moveDownParentMenu is None:
            self.moveDownParentMenu = menu
            menu.add_command(
                label="Move Down",
                command=lambda: self.move(+1),
                accelerator="CTRL-DOWN",
            )

    def updateFromDisplayElement(self):
        de = self.displayElements[self.displayIndex]

        if isinstance(de, VideoDisplayElement):
            # disable text and image

            self.menu.entryconfigure(3, state="disabled")
            self.menu.entryconfigure(4, state="disabled")
            self.menu.entryconfigure(5, state="normal")
        elif isinstance(de, ImageDisplayElement):
            # disable text and video
            self.menu.entryconfigure(3, state="disabled")
            self.menu.entryconfigure(4, state="normal")
            self.menu.entryconfigure(5, state="disabled")
        elif isinstance(de, TextDisplayElement):
            # disable image and video
            self.menu.entryconfigure(3, state="normal")
            self.menu.entryconfigure(4, state="disabled")
            self.menu.entryconfigure(5, state="disabled")
        elif isinstance(de, TestDisplayElement):
            # disable text, image and video
            self.menu.entryconfigure(3, state="disabled")
            self.menu.entryconfigure(4, state="disabled")
            self.menu.entryconfigure(5, state="disabled")

        try:
            if isinstance(de.data, str):
                self.setFontText(de.data, passToDisplayElement=False)
        except:
            print_exception("setFontText")

        try:
            self.setAdjYText(de.adjYText, passToDisplayElement=False)
        except:
            print_exception("setAdjYText")

        try:
            self.setAdjHeightText(de.adjHeightText, passToDisplayElement=False)
        except:
            print_exception("setAdjHeightText")

        try:
            self.setFontPath(de.fontPath, passToDisplayElement=False)
        except:
            print_exception("setFontPath")

        try:
            self.setStartIndex(de.startIndex, passToDisplayElement=False)
        except:
            print_exception("setStartIndex")

        try:
            self.setRepeatCnt(de.repeat, passToDisplayElement=False)
        except:
            print_exception("setRepeatCnt")

        try:
            self.setStopIndex(de.stopIndex, passToDisplayElement=False)
        except:
            print_exception("setStopIndex")

        try:
            self.setMaxIndex(de.maxIndex, passToDisplayElement=False)
        except:
            print_exception("setMaxIndex")

        try:
            self.setCropTop(de.cropTop, passToDisplayElement=False)
        except:
            print_exception("setCropTop")

        try:
            self.setCropBottom(de.cropBottom, passToDisplayElement=False)
        except:
            print_exception("setCropBottom")

        try:
            self.setCropLeft(de.cropLeft, passToDisplayElement=False)
        except:
            print_exception("setCropLeft")

        try:
            self.setCropRight(de.cropRight, passToDisplayElement=False)
        except:
            print_exception("setCropRight")

        try:
            self.setCropWidth(de.videoWidth, passToDisplayElement=False)
        except:
            print_exception("setCropWidth")

        try:
            self.setCropHeight(de.videoHeight, passToDisplayElement=False)
        except:
            print_exception("setCropHeight")

        try:
            self.setTransIn(de.transIn, passToDisplayElement=False)
        except:
            print_exception("setTransIn")

        try:
            self.setTransOut(de.transOut, passToDisplayElement=False)
        except:
            print_exception("setTransOut")

        try:
            self.fontAntiAliasing.set(de.antiAliasing)
        except:
            print_exception("fontAntiAliasing")

        try:
            self.setForegroundColor(de.foregroundColor, passToDisplayElement=False)
        except:
            print_exception("setForegroundColor")

        try:
            self.setBackgroundColor(de.backgroundColor, passToDisplayElement=False)
        except:
            print_exception("setBackgroundColor")

        try:
            self.setForegroundColor(de.topColor, passToDisplayElement=False)
        except:
            print_exception("setTopColor")

        try:
            self.setBackgroundColor(de.bottomColor, passToDisplayElement=False)
        except:
            print_exception("setBottomColor")

        if not self.animate:
            try:
                self.setDuration(de.getDuration(), passToDisplayElement=False)
            except:
                print_exception("setDuration")

    @noEditMode
    def setDisplayElement(self, index):
        if index >= len(self.displayElements):
            index = len(self.displayElements) - 1
        index = max(index, 0)
        self.displayIndex = index
        self.updateFromDisplayElement()
        self.updateListBox()
        if not self.animate:
            self.paint()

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
        self.undos[self.undosIndex] = (
            self.displayIndex,
            Vars.UNDO_CHANGE,
            copy.deepcopy(self.displayElements[self.displayIndex]),
        )
        self.paint(force=True)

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
                self.updateListBox()
                if not self.animate:
                    self.paint()
        except:
            self.cancelUndo = True
            print_exception(funcName)

    def addFontMenus(self, menu):
        if self.fontParentMenu is None:
            self.fontParentMenu = menu
            fontsmenu = Menu(menu)
            menu.add_cascade(label="Fonts", menu=fontsmenu)
            fontCount = 0
            for fontPath in Vars.fonts:
                fontsmenu.add_radiobutton(
                    label=basenameNoExt(fontPath),
                    variable=self.fontIndex,
                    value=fontCount,
                )
                fontCount += 1

            for dName, _sdName, fList in os.walk("/usr/share/fonts/"):
                for fileName in fList:
                    if fnmatch.fnmatch(fileName, "*Sans*.ttf") and not re.match(
                        ".*(armenian|georgian|hebrew|ethiopic|arabic|japanese).*",
                        fileName,
                        re.I,
                    ):
                        fontPath = "%s/%s" % (dName, fileName)
                        try:
                            Vars.fonts.index(fontPath)
                        except:
                            Vars.fonts.append(fontPath)
                            fontsmenu.add_radiobutton(
                                label=basenameNoExt(fontPath),
                                variable=self.fontIndex,
                                value=fontCount,
                            )
                            fontCount += 1

            for dName, _sdName, fList in os.walk("/home/pi/.fonts/"):
                for fileName in fList:
                    if fnmatch.fnmatch(fileName, "*.ttf") and not re.match(
                        ".*problem.*", dName
                    ):
                        fontPath = "%s/%s" % (dName, fileName)
                        try:
                            Vars.fonts.index(fontPath)
                        except:
                            Vars.fonts.append(fontPath)
                            fontsmenu.add_radiobutton(
                                label=basenameNoExt(fontPath),
                                variable=self.fontIndex,
                                value=fontCount,
                            )
                            fontCount += 1

            # add command to each font menu radiobutton
            # need to do it here since fonts needs to
            # be fully populated when adding the command
            # due to closure rules
            lastIndex = fontsmenu.index("end")
            fontIndex = 0
            for menuIndex in range(lastIndex + 1):
                if re.match(".*radio.*", fontsmenu.type(menuIndex)):
                    fontsmenu.entryconfigure(
                        menuIndex,
                        command=lambda fontIndex=fontIndex: self.callDisplayElementFunc(
                            "setFontPath", Vars.fonts[fontIndex]
                        ),
                    )
                    fontIndex += 1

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

    def setAdjYText(self, adjYText, passToDisplayElement=True):
        self.adjYText = adjYText

        if passToDisplayElement:
            self.callDisplayElementFunc("setAdjYText", adjYText)

        if self.adjYTextParentMenu is not None:
            self.adjYTextParentMenu.entryconfigure(
                4, label="Adjust Y Offset: %d px" % self.adjYText
            )

    def queryAdjYText(self):
        dialog = NumberDialog(
            self.root,
            self.adjYText,
            title="Adjust Y Offset",
            label="Pixels:",
            from_=-(min(self.numPixelsY * 5, self.height // 2)),
            to=min(self.numPixelsY * 5, self.height // 2),
        )

        if dialog.value is not None:
            self.setAdjYText(dialog.value)

    def addAdjYTextMenu(self, menu):
        if self.adjYTextParentMenu is None:
            self.adjYTextParentMenu = menu
            menu.add_command(label="Adjust Y Offset: 0 px", command=self.queryAdjYText)

    def setAdjHeightText(self, adjHeightText, passToDisplayElement=True):
        self.adjHeightText = adjHeightText

        if passToDisplayElement:
            self.callDisplayElementFunc("setAdjHeightText", adjHeightText)

        if self.adjHeightTextParentMenu is not None:
            self.adjHeightTextParentMenu.entryconfigure(
                5, label="Adjust Text Height: %d px" % self.adjHeightText
            )

    def queryAdjHeightText(self):
        dialog = NumberDialog(
            self.root,
            self.adjHeightText,
            title="Adjust Height Offset",
            label="Pixels:",
            from_=-(min(self.numPixelsY * 5, self.height // 2)),
            to=min(self.numPixelsY * 5, self.height // 2),
        )

        if dialog.value is not None:
            self.setAdjHeightText(dialog.value)

    def addAdjHeightTextMenu(self, menu):
        if self.adjHeightTextParentMenu is None:
            self.adjHeightTextParentMenu = menu
            menu.add_command(
                label="Adjust Height Offset: 0 px",
                command=self.queryAdjHeightText,
            )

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
        except:
            print_exception()

    def getRepeatCnt(self):
        return self.repeatCnt.get()

    def setRepeatCnt(self, repeatCnt, passToDisplayElement=True):
        if repeatCnt is not None:
            self.repeatCnt.set(repeatCnt)  # will update menu too

            if self.videoMenu is not None:
                self.videoMenu.entryconfigure(
                    1, label="Repeat Cnt: %d" % self.repeatCnt.get()
                )

            if passToDisplayElement:
                self.callDisplayElementFunc("setRepeatCnt", repeatCnt)

    def getStartIndex(self):
        return self.startIndex.get()

    def setStartIndex(self, startIndex, passToDisplayElement=True):
        if startIndex is not None:
            self.startIndex.set(startIndex)  # will update menu too

            if self.videoMenu is not None:
                self.videoMenu.entryconfigure(
                    2, label="Start Index: %d" % self.startIndex.get()
                )

            if passToDisplayElement:
                self.callDisplayElementFunc("setStartIndex", startIndex)

    def getStopIndex(self):
        return self.stopIndex.get()

    def setStopIndex(self, stopIndex, passToDisplayElement=True):
        if stopIndex is not None:
            self.stopIndex.set(stopIndex)  # will update menu too

            if self.videoMenu is not None:
                self.videoMenu.entryconfigure(
                    3, label="Stop Index: %d" % self.stopIndex.get()
                )

            if passToDisplayElement:
                self.callDisplayElementFunc("setStopIndex", stopIndex)

    def setMaxIndex(self, maxIndex, passToDisplayElement=True):
        if maxIndex is not None:
            self.maxIndex.set(maxIndex)  # will update menu too

            if passToDisplayElement:
                self.callDisplayElementFunc("setMaxIndex", maxIndex)

    def getCropTop(self):
        return self.cropTop.get()

    def setCropTop(self, cropTop, passToDisplayElement=True):
        if cropTop is not None:
            self.cropTop.set(cropTop)  # will update menu too

            if self.videoMenu is not None:
                self.videoMenu.entryconfigure(
                    4, label="Crop Top Pixels: %d" % self.cropTop.get()
                )

            if passToDisplayElement:
                self.callDisplayElementFunc("setCropTop", cropTop)

    def getCropBottom(self):
        return self.cropBottom.get()

    def setCropBottom(self, cropBottom, passToDisplayElement=True):
        if cropBottom is not None:
            self.cropBottom.set(cropBottom)  # will update menu too

            if self.videoMenu is not None:
                self.videoMenu.entryconfigure(
                    5, label="Crop Bottom Pixels: %d" % self.cropBottom.get()
                )

            if passToDisplayElement:
                self.callDisplayElementFunc("setCropBottom", cropBottom)

    def getCropLeft(self):
        return self.cropLeft.get()

    def setCropLeft(self, cropLeft, passToDisplayElement=True):
        if cropLeft is not None:
            self.cropLeft.set(cropLeft)  # will update menu too

            if self.videoMenu is not None:
                self.videoMenu.entryconfigure(
                    6, label="Crop Left Pixels: %d" % self.cropLeft.get()
                )

            if passToDisplayElement:
                self.callDisplayElementFunc("setCropLeft", cropLeft)

    def getCropRight(self):
        return self.cropRight.get()

    def setCropRight(self, cropRight, passToDisplayElement=True):
        if cropRight is not None:
            self.cropRight.set(cropRight)  # will update menu too

            if self.videoMenu is not None:
                self.videoMenu.entryconfigure(
                    7, label="Crop Right Pixels: %d" % self.cropRight.get()
                )

            if passToDisplayElement:
                self.callDisplayElementFunc("setCropRight", cropRight)

    def getCropWidth(self):
        return self.cropWidth.get()

    def setCropWidth(self, cropWidth, passToDisplayElement=True):
        if cropWidth is not None:
            self.cropWidth.set(cropWidth)  # will update menu too

            if passToDisplayElement:
                self.callDisplayElementFunc("setCropWidth", cropWidth)

    def getCropHeight(self):
        return self.cropHeight.get()

    def setCropHeight(self, cropHeight, passToDisplayElement=True):
        if cropHeight is not None:
            self.cropHeight.set(cropHeight)  # will update menu too

            if passToDisplayElement:
                self.callDisplayElementFunc("setCropHeight", cropHeight)

    def getTransIn(self):
        global transIns
        ti = transIns[self.transInIndex.get()]
        ti.duration = self.transInDuration
        ti.steps = self.transInSteps
        return ti

    def setTransIn(self, transIn, passToDisplayElement=True):
        if transIn is not None:
            newIndex = None
            for index in range(len(transIns)):  # pylint: disable=consider-using-enumerate
                if transIn.name == transIns[index].name:
                    newIndex = index
                    break

        if newIndex is not None:
            self.transInIndex.set(newIndex)  # will update menu too

            self.transInDuration = transIn.duration
            self.transInSteps = transIn.steps
            self.transInUseOther.set(transIn.useOther)

            if self.transInMenu is not None:
                self.transInMenu.entryconfigure(
                    1, label="Speed: %d ms" % transIn.duration
                )
                self.transInMenu.entryconfigure(2, label="Steps: %d" % transIn.steps)

            if passToDisplayElement:
                self.callDisplayElementFunc("setTransIn", transIn)

    def getTransOut(self):
        global transOuts
        return transOuts[self.transOutIndex.get()]

    def setTransOut(self, transOut, passToDisplayElement=True):
        if transOut is not None:
            newIndex = None
            for index in range(len(transOuts)):  # pylint: disable=consider-using-enumerate
                if transOut.name == transOuts[index].name:
                    newIndex = index
                    break

            if newIndex is not None:
                self.transOutIndex.set(newIndex)  # will update menu too

                self.transOutDuration = transOut.duration
                self.transOutSteps = transOut.steps
                self.transOutUseOther.set(transOut.useOther)

                if self.transOutMenu is not None:
                    self.transOutMenu.entryconfigure(
                        1, label="Speed: %d ms" % transOut.duration
                    )
                    self.transOutMenu.entryconfigure(
                        2, label="Steps: %d" % transOut.steps
                    )

                if passToDisplayElement:
                    self.callDisplayElementFunc("setTransOut", transOut)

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

    def getForegroundColor(self):
        return self.foregroundColor

    def setForegroundColor(self, foregroundColor, passToDisplayElement=True):
        self.foregroundColor = foregroundColor

        if passToDisplayElement:
            self.callDisplayElementFunc("setForegroundColor", foregroundColor)

        if self.colorMenu is not None:
            cc = contrastColor(self.foregroundColor)
            self.colorMenu.entryconfigure(
                1,
                foreground=cc,
                activeforeground=cc,
                background=colorString(self.foregroundColor),
                activebackground=colorString(self.foregroundColor),
            )
        self.foregroundColor = colorTuple(self.foregroundColor)

    def getBackgroundColor(self):
        return self.backgroundColor

    def setBackgroundColor(self, backgroundColor, passToDisplayElement=True):
        self.backgroundColor = backgroundColor

        if passToDisplayElement:
            self.callDisplayElementFunc("setBackgroundColor", backgroundColor)

        if self.colorMenu is not None:
            cc = contrastColor(self.backgroundColor)
            self.colorMenu.entryconfigure(
                2,
                foreground=cc,
                activeforeground=cc,
                background=colorString(self.backgroundColor),
                activebackground=colorString(self.backgroundColor),
            )
        self.backgrounColor = colorTuple(self.backgroundColor)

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
                    color = colorTuple(color)
                    # self.strip.setPixelColor(GRID2LED[ix][iy],
                    #                          Color(color[0],
                    #                                color[1],
                    #                                color[2]))

                    py += stepY
                    iy += 1
                px += stepX
                ix += 1
            # self.strip.show()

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

            # forePaletteMenu = Menu(menu)
            # self.colorMenu.add_cascade(
            #     label="Foreground From Palette", menu=forePaletteMenu
            # )
            # forePaletteMenu.add_command(
            #     label="Reds", command=lambda: self.redsPalette(Vars.FOREGROUND)
            # )
            # forePaletteMenu.add_command(
            #     label="Oranges", command=lambda: self.orangesPalette(Vars.FOREGROUND)
            # )
            # forePaletteMenu.add_command(
            #     label="Yellows", command=lambda: self.yellowsPalette(Vars.FOREGROUND)
            # )
            # forePaletteMenu.add_command(
            #     label="Greens", command=lambda: self.greensPalette(Vars.FOREGROUND)
            # )
            # forePaletteMenu.add_command(
            #     label="LightBlues", command=lambda: self.lightBluesPalette(Vars.FOREGROUND)
            # )
            # forePaletteMenu.add_command(
            #     label="Blues", command=lambda: self.bluesPalette(Vars.FOREGROUND)
            # )
            # forePaletteMenu.add_command(
            #     label="Violets", command=lambda: self.violetsPalette(Vars.FOREGROUND)
            # )
            # backPaletteMenu = Menu(menu)
            # self.colorMenu.add_cascade(
            #     label="Background From Palette", menu=backPaletteMenu
            # )
            # backPaletteMenu.add_command(
            #     label="Reds", command=lambda: self.redsPalette(Vars.BACKGROUND)
            # )
            # backPaletteMenu.add_command(
            #     label="Oranges", command=lambda: self.orangesPalette(Vars.BACKGROUND)
            # )
            # backPaletteMenu.add_command(
            #     label="Yellows", command=lambda: self.yellowsPalette(Vars.BACKGROUND)
            # )
            # backPaletteMenu.add_command(
            #     label="Greens", command=lambda: self.greensPalette(Vars.BACKGROUND)
            # )
            # backPaletteMenu.add_command(
            #     label="LightBlues", command=lambda: self.lightBluesPalette(Vars.BACKGROUND)
            # )
            # backPaletteMenu.add_command(
            #     label="Blues", command=lambda: self.bluesPalette(Vars.BACKGROUND)
            # )
            # backPaletteMenu.add_command(
            #     label="Violets", command=lambda: self.violetsPalette(Vars.BACKGROUND)
            # )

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
        dialog = NumberDialog(
            self.root,
            self.duration,
            title="Set Animation Duration/Speed",
            from_=self.minDuration,
        )
        if dialog.value is not None:
            self.setDuration(dialog.value)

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
        dialog = NumberDialog(
            self.root,
            self.transInDuration,
            title="Set Transition Speed",
            label="Speed:",
            from_=self.minDuration,
        )
        if dialog.value is not None:
            self.setTransInDuration(dialog.value)

    @pause
    def queryTransOutDuration(self):
        dialog = NumberDialog(
            self.root,
            self.transOutDuration,
            title="Set Transition Speed",
            label="Speed:",
            from_=self.minDuration,
        )
        if dialog.value is not None:
            self.setTransOutDuration(dialog.value)

    def setTransInDuration(self, duration, passToDisplayElement=True):
        self.transInDuration = duration

        if passToDisplayElement:
            self.callDisplayElementFunc("setTransInDuration", duration)

        if self.transInMenu is not None:
            self.transInMenu.entryconfigure(
                1, label="Speed: %d ms" % self.transInDuration
            )

        for transIn in transIns:
            transIn.duration = duration

    def setTransOutDuration(self, duration, passToDisplayElement=True):
        self.transOutDuration = duration

        if passToDisplayElement:
            self.callDisplayElementFunc("setTransOutDuration", duration)

        if self.transOutMenu is not None:
            self.transOutMenu.entryconfigure(
                1, label="Speed: %d ms" % self.transOutDuration
            )

        for transOut in transOuts:
            transOut.duration = duration

    @pause
    def queryTransInSteps(self):
        dialog = NumberDialog(
            self.root,
            self.transInSteps,
            label="Steps:",
            to=self.numPixelsX * self.numPixelsY,
        )
        if dialog.value is not None:
            self.setTransInSteps(dialog.value)

    @pause
    def queryTransOutSteps(self):
        dialog = NumberDialog(
            self.root,
            self.transOutSteps,
            label="Steps:",
            to=self.numPixelsX * self.numPixelsY,
        )
        if dialog.value is not None:
            self.setTransOutSteps(dialog.value)

    def setTransInSteps(self, steps, passToDisplayElement=True):
        self.transInSteps = steps

        if passToDisplayElement:
            self.callDisplayElementFunc("setTransInSteps", steps)

        if self.transInMenu is not None:
            self.transInMenu.entryconfigure(2, label="Steps: %d" % self.transInSteps)

        for transIn in transIns:
            transIn.steps = steps

    def setTransOutSteps(self, steps, passToDisplayElement=True):
        self.transOutSteps = steps

        if passToDisplayElement:
            self.callDisplayElementFunc("setTransOutSteps", steps)

        if self.transOutMenu is not None:
            self.transOutMenu.entryconfigure(2, label="Steps: %d" % self.transOutSteps)

        for transOut in transOuts:
            transOut.steps = steps

    def setTransInUseOther(self):
        self.callDisplayElementFunc("setTransInUseOther", self.transInUseOther.get())
        if self.transInUseOther.get():
            # unset next elements transIn to None
            prevIndex = (self.displayIndex - 1) % len(self.displayElements)
            if prevIndex != self.displayIndex:
                (prevIndex, self.displayIndex) = (self.displayIndex, prevIndex)
                self.callDisplayElementFunc("setTransOut", transOuts[0])
                (prevIndex, self.displayIndex) = (self.displayIndex, prevIndex)
                self.updateListBox()
                if not self.animate:
                    self.paint()

    def setTransOutUseOther(self):
        self.callDisplayElementFunc("setTransOutUseOther", self.transOutUseOther.get())
        if self.transOutUseOther.get():
            # unset next elements transout to None
            nextIndex = (self.displayIndex + 1) % len(self.displayElements)
            if nextIndex != self.displayIndex:
                (nextIndex, self.displayIndex) = (self.displayIndex, nextIndex)
                self.callDisplayElementFunc("setTransIn", transIns[0])
                (nextIndex, self.displayIndex) = (self.displayIndex, nextIndex)
                self.updateListBox()
                if not self.animate:
                    self.paint()

    def getTransitionsMenu(self, menu):
        if self.transitionMenu is None:
            self.transitionMenu = Menu(menu)
            self.transInMenu = Menu(menu)
            self.transitionMenu.add_cascade(label="In", menu=self.transInMenu)

            self.transInMenu.add_command(
                label="Speed: %d ms" % self.transInDuration,
                command=self.queryTransInDuration,
            )
            self.transInMenu.add_command(
                label="Steps: %d" % self.transInSteps,
                command=self.queryTransInSteps,
            )
            self.transInMenu.add_checkbutton(
                label="With Previous",
                variable=self.transInUseOther,
                command=self.setTransInUseOther,
                onvalue=True,
                offvalue=False,
            )
            self.transInMenu.add_separator()

            transInCount = 0
            while transInCount < len(transIns):
                self.transInMenu.add_radiobutton(
                    label=transIns[transInCount].name,
                    variable=self.transInIndex,
                    value=transInCount,
                    command=lambda: self.setTransIn(self.getTransIn()),
                )
                transInCount += 1

            self.transOutMenu = Menu(menu)
            self.transitionMenu.add_cascade(label="Out", menu=self.transOutMenu)

            self.transOutMenu.add_command(
                label="Speed: %d ms" % self.transOutDuration,
                command=self.queryTransOutDuration,
            )
            self.transOutMenu.add_command(
                label="Steps: %d" % self.transOutSteps,
                command=self.queryTransOutSteps,
            )
            self.transOutMenu.add_checkbutton(
                label="With Next",
                variable=self.transOutUseOther,
                command=self.setTransOutUseOther,
                onvalue=True,
                offvalue=False,
            )
            self.transOutMenu.add_separator()

            transOutCount = 0
            while transOutCount < len(transOuts):
                self.transOutMenu.add_radiobutton(
                    label=transOuts[transOutCount].name,
                    variable=self.transOutIndex,
                    value=transOutCount,
                    command=lambda: self.setTransOut(self.getTransOut()),
                )
                transOutCount += 1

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
            replaceMenu = Menu(self.imageMenu)
            self.imageMenu.add_cascade(label="Replace Image", menu=replaceMenu)

            try:
                if Image.LANCZOS is not None:
                    replaceMenu.add_command(
                        label="Lanczos Scaling",
                        command=lambda: self.replaceImage(sampling=Image.LANCZOS),
                    )
            except:
                pass

            try:
                if Image.BICUBIC is not None:
                    replaceMenu.add_command(
                        label="Bicubic Scaling",
                        command=lambda: self.replaceImage(sampling=Image.BICUBIC),
                    )
            except:
                pass

            try:
                if Image.BILINEAR is not None:
                    replaceMenu.add_command(
                        label="Bilinear Scaling",
                        command=lambda: self.replaceImage(sampling=Image.BILINEAR),
                    )
            except:
                pass

            try:
                if Image.NEAREST is not None:
                    replaceMenu.add_command(
                        label="Nearest Scaling",
                        command=lambda: self.replaceImage(sampling=Image.NEAREST),
                    )
            except:
                pass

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

    def queryRepeatCnt(self):
        dialog = NumberDialog(
            self.root,
            self.repeatCnt.get(),
            title="Set Number of Video Repeats",
            label="#:",
            from_=1,
            to=10,
        )
        if dialog.value is not None:
            self.setRepeatCnt(dialog.value)

    def queryStartIndex(self):
        dialog = NumberDialog(
            self.root,
            self.startIndex.get(),
            title="Set Video Start Index",
            label="Index:",
            from_=0,
            to=self.stopIndex.get(),
        )
        if dialog.value is not None:
            self.setStartIndex(dialog.value)

    def queryStopIndex(self):
        dialog = NumberDialog(
            self.root,
            self.stopIndex.get(),
            title="Set Video Stop Index",
            label="Index:",
            from_=self.startIndex.get(),
            to=self.maxIndex.get(),
        )
        if dialog.value is not None:
            self.setStopIndex(dialog.value)

    def queryCropTop(self):
        dialog = NumberDialog(
            self.root,
            self.cropTop.get(),
            title="Crop Top Pixels",
            label="Pixel:",
            from_=0,
            to=self.cropHeight.get(),
        )
        if dialog.value is not None:
            self.setCropTop(dialog.value)

    def queryCropBottom(self):
        dialog = NumberDialog(
            self.root,
            self.cropBottom.get(),
            title="Crop Bottom Pixels",
            label="Pixels:",
            from_=0,
            to=self.cropHeight.get(),
        )
        if dialog.value is not None:
            self.setCropBottom(dialog.value)

    def queryCropLeft(self):
        dialog = NumberDialog(
            self.root,
            self.cropLeft.get(),
            title="Crop Left Pixels",
            label="Pixels:",
            from_=0,
            to=self.cropWidth.get(),
        )
        if dialog.value is not None:
            self.setCropLeft(dialog.value)

    def queryCropRight(self):
        dialog = NumberDialog(
            self.root,
            self.cropRight.get(),
            title="Crop Right Pixels",
            label="Pixel:",
            from_=0,
            to=self.cropWidth.get(),
        )
        if dialog.value is not None:
            self.setCropRight(dialog.value)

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
