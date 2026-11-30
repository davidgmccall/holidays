from pathlib import Path

from time_utils import utc_now


class Vars:
    START_TIMESTAMP = utc_now()
    PUSHOVER_ENABLED = True
    REBOOT_DAYS = 3
    REBOOT_HOUR = 4

    GRID_X_STEP_WIDTH = 40
    GRID_Y_STEP_HEIGHT = 40

    DISPLAY_X_WIDTH = 560
    DISPLAY_Y_HEIGHT = 1000

    PREFERRED_IMAGE_X_WIDTH = 900
    PREFERRED_IMAGE_Y_HEIGHT = 1600

    PROPERORIENTATION = True

    SCREEN_X_WIDTH = 900
    SCREEN_Y_HEIGHT = 1600

    NO_DIRECTION = 0
    FORWARDS = 1
    BACKWARDS = 2

    TRANSITION_IN = 3
    TRANSITION_OUT = 4

    FOREGROUND = 5
    BACKGROUND = 6

    REPLACE = 7
    MERGE = 8

    LEFT = False
    RIGHT = False
    INPIN = 5  # for left, swap for right
    INSYNC = None
    OUTPIN = 6  # for left, swap for right
    OUTSYNC = None
    SIMULATE = False
    # Both simulated displays rendezvous under the same trusted user home.
    SIMULATE_LEFT = str(Path.home() / ".holiday-display-sync" / "left")
    SIMULATE_RIGHT = str(Path.home() / ".holiday-display-sync" / "right")
    SIMULATE_WAIT = 0.001

    TOOL_SELECTION = 0
    TOOL_POINT = 1
    TOOL_ERASE = 2
    TOOL_LINE = 3
    TOOL_BOX = 4
    TOOL_FILLED_BOX = 5
    TOOL_CIRCLE = 6
    TOOL_FILLED_CIRCLE = 7
    TOOL_FILL = 8
    TOOL_BRIGHTEN_PIXEL = 9
    TOOL_DARKEN_PIXEL = 10

    UNDO_MAX_NUM = 50
    UNDO_INSERT = 0
    UNDO_DELETE = 1
    UNDO_CHANGE = 2
    UNDO_MOVE = 3

    EDITMODE = False

    fonts = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf",
    ]

    DEBUG = False
    TRACE = False
    IGNORE = set()
    IGNORE.add(
        "fill",
    )
    IGNORE.add(
        "updateFromDisplayElement",
    )
