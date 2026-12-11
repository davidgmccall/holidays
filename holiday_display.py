#! /usr/bin/env python3
import os
import socket
import sys

# Select a host-local bytecode cache before importing application modules.
# The environment carries the selected prefix across os.exec* restarts.
if __name__ == "__main__":
    sys.pycache_prefix = os.path.abspath(sys.pycache_prefix or os.path.join(
        os.path.expanduser("~"), ".cache", "holiday-display", "pycache", socket.gethostname()))
    os.environ["PYTHONPYCACHEPREFIX"] = sys.pycache_prefix

from bisect import bisect_left
from contextlib import nullcontext
from pathlib import Path
import re
from tkinter import Tk

from push_notifications import application_token, push_message

# just to get individual screen sizes
from PySide6.QtGui import QGuiApplication  # pylint: disable=no-name-in-module

from common_factors import cf
from display import Display
from global_vars import Vars
from regexp import RegexEqual
from seasons import Seasons
from source_watch import RestartRequest, SourceWatch
from syncer import Syncer

__version__ = "1.1.0"

try:
    import gpiozero  # pylint: disable=unused-import,import-error

    Vars.SIMULATE = False
except Exception:
    Vars.SIMULATE = True


def _grid_factor(height, width, minimum):
    """Choose the smallest common factor at least minimum, or the largest."""
    factors = cf(height, width)
    return factors[min(bisect_left(factors, minimum), len(factors) - 1)]


def main(argv=None):
    if argv is None:
        argv = sys.argv

    print(f"Holiday Display version {__version__}", flush=True)
    root = Tk()

    # defaults
    Vars.PUSHOVER_ENABLED = True
    auto_restart = True
    seasonPath = None
    holFileName = None
    holActual = None
    images = []
    videos = []

    Vars.SCREEN_Y_HEIGHT = root.winfo_screenheight()
    Vars.SCREEN_X_WIDTH = root.winfo_screenwidth()

    app = QGuiApplication()
    for s in app.screens():
        w, h = s.size().toTuple()
        if Vars.SCREEN_X_WIDTH > w or Vars.SCREEN_Y_HEIGHT > h:
            Vars.SCREEN_X_WIDTH = w
            Vars.SCREEN_Y_HEIGHT = h

    fullscreen = False
    animate = False
    autoSunSetRise = True
    pos = "+0+0"

    dh = Vars.DISPLAY_Y_HEIGHT
    dw = Vars.DISPLAY_X_WIDTH
    gh = Vars.GRID_Y_STEP_HEIGHT
    gw = Vars.GRID_X_STEP_WIDTH
    ph = Vars.PREFERRED_IMAGE_Y_HEIGHT
    pw = Vars.PREFERRED_IMAGE_X_WIDTH
    sh = Vars.SCREEN_Y_HEIGHT
    sw = Vars.SCREEN_X_WIDTH
    inpin = None
    outpin = None

    firstArg = True
    showHelp = False
    whPassed = False
    animatePassed = False
    autoSunSetRisePassed = False

    ERRORS = []

    for arg in argv:
        if not firstArg:
            if re.match("^-*h(e(l(p)?)?)?$", arg) and not re.match(r".*\.hol$", arg):
                showHelp = True
            elif arg == "--no-auto-restart":
                auto_restart = False
            elif arg in ("--no-pushover", "no-pushover", "nopushover"):
                Vars.PUSHOVER_ENABLED = False
            elif re.match("^-*fu(l(l(s(c(r(e(e(n)?)?)?)?)?)?)?)?$", arg):
                fullscreen = True
            elif re.match("^-*an(i(m(a(t(e)?)?)?)?)?$", arg):
                animate = True
                animatePassed = True
            elif re.match("^-*au(t(o)?)?.*$", arg):
                autoSunSetRise = True
                autoSunSetRisePassed = True
            elif re.match("^-*nofu(l(l(s(c(r(e(e(n)?)?)?)?)?)?)?)?$", arg):
                fullscreen = False
            elif re.match("^-*noan(i(m(a(t(e)?)?)?)?)?$", arg):
                animate = False
                animatePassed = True
            elif re.match("^-*noau(t(o)?)?$", arg):
                autoSunSetRise = False
                autoSunSetRisePassed = True
            elif re.match("^-*de(b(u(g)?)?)?$", arg):
                Vars.DEBUG = True
            elif re.match("^-*t(r(a(c(e)?)?)?)?$", arg):
                Vars.DEBUG = True
                Vars.TRACE = True
            elif re.match("^[-+]\\d+[-+]\\d+$", arg):
                pos = arg
            elif re.match(r"^-*[sS][eE]([aA]([sS]([oO]([nN]([sS])?)?)?)?)?=(.+)$", arg):
                seasonPath = re.sub(r"^.*=", "", arg)
            elif re.match(r"^-*[iI]([nN]([pP]([iI]([nN])?)?)?)?=(\d+)$", arg):
                inpin = int(re.sub(r"^.*=", "", arg))
            elif re.match(r"^-*[oO]([uU]([tT]([pP]([iI]([nN])?)?)?)?)?=(\d+)$", arg):
                outpin = int(re.sub(r"^.*=", "", arg))
            elif re.match(
                r"^-*[sS][iI]([mM]([uU]([lL]([aA]([tT]([eE])?)?)?)?)?)?$", arg
            ):
                Vars.SIMULATE = True
            elif re.match(r"^-*[lL]([eE]([fF]([tT])?)?)?$", arg):
                Vars.LEFT = True
            elif re.match(r"^-*[rR]([iI]([gG]([hH]([tT])?)?)?)?$", arg):
                Vars.RIGHT = True
            elif re.match(r"^-*.+=(\d+),(\d+)$", arg):
                passedSize = re.match(r"^-*([^-=]+)=(\d+)[,x](\d+)$", arg)
                match RegexEqual(passedSize.group(1)):
                    case r"[dD][iI]([sS]([pP]([lL]([aA]([yY])?)?)?)?)?":
                        dw = int(passedSize.group(2))
                        dh = int(passedSize.group(3))
                    case r"[gG]([rR]([iI]([dD])?)?)?":
                        gw = int(passedSize.group(2))
                        gh = int(passedSize.group(3))
                    case r"[pP]([rR]([eE]([fF]([fF]([eE]([rR]([rR]([eE]([dD])?)?)?)?)?)?)?)?)?":
                        pw = int(passedSize.group(2))
                        ph = int(passedSize.group(3))
                    case r"[sS][cC]([rR]([eE]([eE]([nN])?)?)?)?":
                        sw = int(passedSize.group(2))
                        sh = int(passedSize.group(3))
                whPassed = True
            elif arg.endswith((".hol", ".left", ".right")):
                holFileName = arg
                if arg.endswith(".left"):
                    Vars.LEFT = True
                elif arg.endswith(".right"):
                    Vars.RIGHT = True
            elif arg.lower().endswith((".png", ".jpg", ".jpeg")):
                images.append(arg)
            elif arg.lower().endswith((".mp4", ".mov", ".gif")):
                videos.append(arg)
            else:
                ERRORS.append(f"ERROR: Unknown argument passed {arg}")

        firstArg = False

    minGCD = max(20, int(Vars.SCREEN_Y_HEIGHT / 50))
    if not whPassed:
        if fullscreen:
            deduction = 0
            dh = ph
            dw = pw
        else:
            deduction = 0

        maxDeduction = Vars.SCREEN_Y_HEIGHT / 2
        gcd = 0
        while gcd < minGCD and deduction < maxDeduction:
            dh = int(Vars.SCREEN_Y_HEIGHT) - deduction
            dw = int(9 / 16 * dh / 20) * 20
            deduction += 1
            gcd = _grid_factor(dh, dw, minGCD)
    else:
        gcd = _grid_factor(dh, dw, minGCD)

    Vars.DISPLAY_X_WIDTH = dw
    Vars.DISPLAY_Y_HEIGHT = dh

    Vars.GRID_X_STEP_WIDTH = gcd  # int(w/gcd)
    Vars.GRID_Y_STEP_HEIGHT = gcd  # int(h/gcd)

    Vars.PREFERRED_IMAGE_X_WIDTH = pw
    Vars.PREFERRED_IMAGE_Y_HEIGHT = ph

    Vars.SCREEN_X_WIDTH = sw
    Vars.SCREEN_Y_HEIGHT = sh

    seasons = None
    if seasonPath is not None:
        if os.path.isfile(seasonPath):
            seasons = Seasons(seasonPath)

            if not animatePassed:
                animate = True

            if not autoSunSetRisePassed:
                autoSunSetRise = True

            if holFileName is None:
                holFileName, holActual = seasons.get_file_name_and_actual()
        else:
            print(f"ERROR: Seasons file does not exist or is not a regular file: {seasonPath}", file=sys.stderr)
            root.destroy()
            sys.exit(1)

    if Vars.RIGHT:
        saveOUTPIN, saveINPIN = Vars.OUTPIN, Vars.INPIN
        if inpin is None:
            Vars.INPIN = saveOUTPIN
        else:
            Vars.INPIN = inpin

        if outpin is None:
            Vars.OUTPIN = saveINPIN
        else:
            Vars.OUTPIN = outpin
    else:
        if inpin is not None:
            Vars.INPIN = inpin

        if outpin is not None:
            Vars.OUTPIN = outpin

    syncer = None
    if Vars.LEFT or Vars.RIGHT:
        # set up
        syncer = Syncer(Vars.LEFT, Vars.OUTPIN, Vars.INPIN, Vars.SIMULATE)

    if syncer:
        holFileName = syncer.filename(holFileName)

    if showHelp:
        print("holiday_display.py [help] [[no]auto] [[no]animate] [[no]fullscreen]")
        print(
            "                   [grid=w,h] [screen=w,h] [display=w,h] [preferred=w,h]"
        )
        print("                   [seasons=path-to-seasons.json]")
        print("                   [+|-###+|-###] [filename.{hol|left|right}]")
        print("                   [simulate] [left] [right] [inpin=#] [outpin=#]")
        print("                   [debug] [trace] [--no-pushover] [--no-auto-restart]\n")
        print(" +|-###+|-### specifies the screen position\n")

    print("holiday filename=", holFileName)
    print("  holiday actual=", holActual)
    print("   display width=", dw)
    print("  display height=", dh)
    print("      grid width=", gw)
    print("     grid height=", gh)
    print(" preferred width=", pw)
    print("preferred height=", ph)
    print("      screen pos=", pos)
    print("    screen width=", sw)
    print("   screen height=", sh)
    print("         animate=", animate)
    print("            auto=", autoSunSetRise)
    print("      fullscreen=", fullscreen)
    print("         seasons=", seasonPath)
    print("          images=", images)
    print("          videos=", videos)
    print("          in pin=", Vars.INPIN)
    print("         out pin=", Vars.OUTPIN)
    print("            left=", Vars.LEFT)
    print("           right=", Vars.RIGHT)
    print("        simulate=", Vars.SIMULATE)
    print("         started=", Vars.START_TIMESTAMP)
    print("        pushover=", Vars.PUSHOVER_ENABLED)
    print("    auto restart=", auto_restart)

    if Vars.INPIN == Vars.OUTPIN:
        ERRORS.append(f"ERROR: INPIN={Vars.INPIN} cannot equal OUTPUT={Vars.OUTPIN}")

    if Vars.LEFT and Vars.LEFT == Vars.RIGHT:
        ERRORS.append("ERROR: Either LEFT or RIGHT maybe true not both")

    if showHelp or len(ERRORS) > 0:
        for err in ERRORS:
            print(err, file=sys.stderr)
        sys.exit()

    Vars.PROPERORIENTATION = Vars.SCREEN_Y_HEIGHT > Vars.SCREEN_X_WIDTH

    root.resizable(True, True)
    root.geometry(f"{dw * 2 + 18}x{dh + 14}{pos}")
    prog = Display(
        root,
        displaySize=(Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT),
        gridSize=(Vars.GRID_X_STEP_WIDTH, Vars.GRID_Y_STEP_HEIGHT),
        animate=animate,
        fullscreen=fullscreen,
        autoSunSetRise=autoSunSetRise,
        seasons=seasons,
        syncer=syncer,
    )

    if fullscreen and Vars.PROPERORIENTATION:
        root.attributes("-fullscreen", True)
        root.overrideredirect(1)
        # keys are not recognized when in full screen
        # so quit when click any place witht the mouse
        root.bind("<Button-1>", prog.fullscreenClick)
    elif fullscreen and not Vars.PROPERORIENTATION:
        fullscreen = False
        print("WARN: Fullscreen not enabled since invalid screen orientation")

    prog.openFile(holFileName, holActual=holActual)

    for img in images:
        print(f"Adding Image '{img}'")
        prog.addImage(imageFileName=img)

    for vid in videos:
        print(f"Adding Video '{vid}'")

        prog.addVideo(videoFileName=vid)

    prog.clearUndos()

    root.bind("<space>", lambda _: prog.stepAnimationForward())
    root.bind("f", lambda _: prog.stepAnimationForward())
    root.bind("b", lambda _: prog.stepAnimationBackward())
    root.bind("<BackSpace>", lambda _: prog.stepAnimationBackward())
    root.bind("<Delete>", lambda _: prog.stepAnimationBackward())
    root.bind("s", lambda _: prog.toggleAnimation())
    root.bind("d", lambda _: prog.queryDuration())
    root.bind("<Control-o>", lambda _: prog.open(replaceOrMerge=Vars.REPLACE))
    root.bind("<Control-m>", lambda _: prog.open(replaceOrMerge=Vars.REPLACE))
    root.bind("<Control-i>", lambda _: prog.importFile())
    root.bind("<Control-s>", lambda _: prog.save())
    root.bind("<Control-a>", lambda _: prog.saveAs())
    root.bind("<Control-q>", lambda _: prog.quit())
    root.bind("<Escape>", lambda _: prog.quit())
    root.bind("<Control-c>", lambda _: prog.copy(erase=False))
    root.bind("<Alt-w>", lambda _: prog.copy(erase=False))
    root.bind("<Control-x>", lambda _: prog.copy(erase=True))
    root.bind("<Control-w>", lambda _: prog.copy(erase=True))
    root.bind("<Control-v>", lambda _: prog.paste())
    root.bind("<Control-y>", lambda _: prog.paste())
    root.bind("<Control-z>", lambda _: prog.undo())
    root.bind("<Control-r>", lambda _: prog.redo())
    root.bind("<Control-a>", lambda _: prog.selectAll())
    root.bind("<Alt-a>", lambda _: prog.clearSelection())
    root.bind("<Control-e>", lambda _: prog.toggleEditMode())
    root.bind("<Control-space>", lambda _: prog.setAnimation(not prog.animate))
    root.bind("e", lambda _: prog.toggleEditMode())
    root.bind("v", lambda _: prog.flipImageVertically())
    root.bind("h", lambda _: prog.flipImageHorizontally())
    root.bind("<Shift-Left>", lambda _: prog.shift_image(1, 0))
    root.bind("<Shift-Right>", lambda _: prog.shift_image(-1, 0))
    root.bind("<Shift-Up>", lambda _: prog.shift_image(0, 1))
    root.bind("<Shift-Down>", lambda _: prog.shift_image(0, -1))
    root.bind("<Control-Up>", lambda _: prog.move(-1))
    root.bind("<Control-Down>", lambda _: prog.move(+1))
    root.bind("<Prior>", lambda _: prog.prior())
    root.bind("<Up>", lambda _: prog.prior())
    root.bind("<Down>", lambda _: prog.next())
    root.bind("p", lambda _: prog.prior())
    root.bind("<Next>", lambda _: prog.next())
    root.bind("n", lambda _: prog.next())
    root.bind("<Home>", lambda _: prog.home())
    root.bind("<Key-1>", lambda _: prog.home())
    root.bind("<Key-2>", lambda _: prog.setDisplayElement(1))
    root.bind("<Key-3>", lambda _: prog.setDisplayElement(2))
    root.bind("<Key-4>", lambda _: prog.setDisplayElement(3))
    root.bind("<Key-5>", lambda _: prog.setDisplayElement(4))
    root.bind("<Key-6>", lambda _: prog.setDisplayElement(5))
    root.bind("<Key-7>", lambda _: prog.setDisplayElement(6))
    root.bind("<Key-8>", lambda _: prog.setDisplayElement(7))
    root.bind("<Key-9>", lambda _: prog.setDisplayElement(8))
    root.bind("<End>", lambda _: prog.end())
    root.bind("<Key-0>", lambda _: prog.end())
    # root.bind("<Key>",       lambda _ : printEvent(e))

    root.protocol("WM_DELETE_WINDOW", prog.quit)

    if Vars.PUSHOVER_ENABLED:
        push_message(
            f"{socket.gethostname()} holiday display starting",
            app_token=application_token(),
        )

    if not prog.animate:
        root.after(1500, prog.paint)

    restart = RestartRequest(prog, Path(__file__).resolve(), argv[1:])
    try:
        with (SourceWatch(root, Path(__file__).resolve().parent,
                          on_change=restart.request, season_path=seasonPath)
              if auto_restart else nullcontext()):
            root.mainloop()
    finally:
        root.destroy()
    return restart.finish()


if __name__ == "__main__":
    retVal=main()
    sys.exit(retVal)
