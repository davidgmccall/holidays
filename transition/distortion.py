"""Deterministic geometric distortions with vectorized OpenCV remapping."""
import math

import cv2
import numpy as np
from PIL import Image

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition


def _horizontal(x, y, strength, phase):
    return x + 0.30 * strength * np.sin(3 * np.pi * y - phase), y


def _vertical(x, y, strength, phase):
    return x, y + 0.30 * strength * np.sin(3 * np.pi * x - phase)


def _ripple(x, y, strength, phase):
    radius = np.hypot(x, y)
    shift = 0.20 * strength * np.sin(9 * np.pi * radius - phase)
    scale = 1 + shift / np.maximum(radius, 0.10)
    return x * scale, y * scale


def _rotate(x, y, angle):
    cosine, sine = np.cos(angle), np.sin(angle)
    return x * cosine - y * sine, x * sine + y * cosine


def _twist(x, y, strength, phase):
    # Broad counter-rotation: upper and lower halves turn opposite ways.
    return _rotate(x, y, 0.85 * strength * np.tanh(3 * y))


def _swirl(x, y, strength, phase):
    # A localized vortex, fading toward the edges of the display.
    return _rotate(x, y, 2.6 * strength * np.exp(-2.8 * (x*x + y*y)))


def _squeeze(x, y, strength, phase):
    return x / (1 - 0.48 * strength), y


def _kaleidoscope(x, y, strength, phase):
    radius = np.hypot(x, y)
    angle = np.arctan2(y, x)
    sector = np.pi / 3
    folded = np.abs((angle + sector / 2) % sector - sector / 2)
    return ((1 - strength) * x + strength * radius * np.cos(folded),
            (1 - strength) * y + strength * radius * np.sin(folded))


def _heat_haze(x, y, strength, phase):
    envelope = (1 - np.tanh(y)) / 2
    return (x + 0.10 * strength * envelope * np.sin(17*y + 5*x + phase),
            y + 0.045 * strength * np.sin(21*x - 9*y - phase))


DISTORTION_EFFECTS = {
    'Horizontal Wave': _horizontal,
    'Vertical Wave': _vertical,
    'Ripple': _ripple,
    'Twist': _twist,
    'Swirl': _swirl,
    'Squeeze': _squeeze,
    'Kaleidoscope': _kaleidoscope,
    'Heat Haze': _heat_haze,
}
DISTORTION_NAMES = tuple(DISTORTION_EFFECTS)


def render_effect(name, old, new, progress):
    """Blend the images, warp once, and preserve exact endpoints."""
    if progress <= 0:
        return old.copy()
    if progress >= 1:
        return new.copy()
    width, height = old.size
    # Physical pixel distances, rather than independently stretching axes.
    scale = max(1.0, min(width, height) / 2)
    cx, cy = (width - 1) / 2, (height - 1) / 2
    y, x = np.indices((height, width), dtype=np.float32)
    x, y = (x - cx) / scale, (y - cy) / scale
    strength = math.sin(math.pi * progress)
    phase = 2 * math.pi * progress
    sx, sy = DISTORTION_EFFECTS[name](x, y, strength, phase)
    map_x = np.ascontiguousarray(sx * scale + cx, dtype=np.float32)
    map_y = np.ascontiguousarray(sy * scale + cy, dtype=np.float32)
    frame = np.asarray(Image.blend(old, new, progress))
    warped = cv2.remap(frame, map_x, map_y, cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REFLECT_101)
    return Image.fromarray(warped)


class Distortion(Transition):
    """Serializable effect with the established transition playback contract."""

    def __init__(self, duration=30, steps=45, direction=Vars.TRANSITION_IN,
                 useOther=False, name='Horizontal Wave'):
        super().__init__(duration=duration, steps=steps, direction=direction,
                         useOther=useOther, name=name)

    def display(self, image, width, height, otherImage=None, background='#000000'):
        if self.atEnd or Vars.EDITMODE or image is None:
            self.reset(Vars.NO_DIRECTION, active=False)
            return None
        self.reset(Vars.NO_DIRECTION, active=True)
        current = self._prepareRGBAImage(image)
        blank = Image.new('RGBA', current.size, colorTuple(background) + (255,))
        current = Image.alpha_composite(blank, current)
        other = blank
        if self.useOther and otherImage is not None:
            other = Image.alpha_composite(blank, self._prepareRGBAImage(otherImage))
        old, new = (other, current) if self.direction == Vars.TRANSITION_IN else (current, other)
        return render_effect(self.name, old, new, self.step / self.steps)
