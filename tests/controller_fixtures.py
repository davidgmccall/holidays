"""Shared headless controller factories; each call returns fresh mocks."""
import os
import sys
import types
import time
from datetime import datetime, timedelta
from unittest.mock import Mock
from PIL import Image

if 'pushover' not in sys.modules:
    try:
        import pushover
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')
from display import Display
from global_vars import Vars


def scheduling_controller():
    c = Display.__new__(Display)
    c.displayElements = ['original', 'second']
    c.displayIndex = 0
    c.undos = []
    c.undosIndex = -1
    c.undoParentMenu = None
    c.animate = False
    c.autoSunSetRise = False
    c.seasons = None
    c.job = None
    c.root = Mock()
    c.duration = 15
    c.minDuration = 25
    c.debugSunSetRise = datetime.now().astimezone() + timedelta(days=1)
    c.lastSunSetRiseGet = time.monotonic()
    c.sunriseHour, c.sunriseMinute = 0, 0
    c.sunsetHour, c.sunsetMinute = 23, 59
    c.redraw = Mock()
    c.setAnimation = Mock(side_effect=lambda value: setattr(c, 'animate', value))
    c.setDisplayElement = Mock(side_effect=lambda index: setattr(c, 'displayIndex', index))
    return c


def editing_controller():
    c = Display.__new__(Display)
    c.animate = False
    c.editMode = True
    c.inSaveUndo = True
    c.cancelUndo = False
    c.root = Mock()
    c.setAnimation = Mock()
    c.displayIndex = 0
    c.displayElements = [Mock()]
    c.paint = Mock()
    c.updateListBox = Mock()
    return c


def shape_controller():
    obj = Display.__new__(Display)
    obj.image = Image.new('RGB', (12, 12), 'black')
    obj.saveImage = obj.image.copy()
    obj.getForegroundColor = Mock(return_value='#ff0000')
    obj.getBackgroundColor = Mock(return_value='#0000ff')
    obj.paint = Mock()
    obj.canvas = {'width': 120}
    obj.displayIndex = 0
    obj.displayElements = [object()]
    return obj


def media_controller():
    c = Display.__new__(Display)
    c.width, c.height = 12, 8
    c.backgroundColor = '#000000'
    c.foregroundColor = '#FFFFFF'
    c.image = Image.new('RGB', (12, 8), 'black')
    c.lastImageFileName = None
    c.lastVideoFileName = None
    c.displayElements = []
    c.displayIndex = 0
    c.duration = 5
    c.animate = False
    c.setAnimation = Mock()
    c.setDisplayElement = Mock()
    c.removeTest = Mock()
    c.paint = Mock()
    c.inSaveUndo = True
    c.undos = []
    c.undosIndex = 0
    c.undoParentMenu = None
    c.cancelUndo = False
    return c


def transition_controller():
    obj = Display.__new__(Display)
    obj.transitionMenu = None
    obj.transInMenu = None
    obj.transOutMenu = None
    obj.transInDuration = 100
    obj.transOutDuration = 200
    obj.transInSteps = 4
    obj.transOutSteps = 5
    for name in ('transInUseOther', 'transOutUseOther', 'transInIndex', 'transOutIndex'):
        setattr(obj, name, Mock())
    obj.getTransIn = Mock(return_value='in')
    obj.getTransOut = Mock(return_value='out')
    obj.setTransIn = Mock()
    obj.setTransOut = Mock()
    return obj
