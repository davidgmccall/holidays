"""Geometric reveals shared by incoming and outgoing transitions."""
from math import hypot

from PIL import Image, ImageChops, ImageDraw

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition


REVEAL_NAMES = ("Iris", "Curtain", "Diamond", "Venetian Blinds",
                "Clock Sweep", "Diagonal Wipe", "Soft-edge Wipe")


def _iris(draw, width, height, progress):
    cx, cy = (width - 1) / 2, (height - 1) / 2
    radius = hypot(cx, cy) * progress
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=255)


def _curtain(draw, width, height, progress):
    # Center-out opening, using the exact number of revealed columns.
    count = int(width * progress)
    if count:
        left = (width - count) // 2
        draw.rectangle((left, 0, left + count - 1, height - 1), fill=255)


def _diamond(draw, width, height, progress):
    cx, cy = (width - 1) / 2, (height - 1) / 2
    dx, dy = (width - 1) * progress, (height - 1) * progress
    draw.polygon([(cx, cy - dy), (cx + dx, cy), (cx, cy + dy),
                  (cx - dx, cy)], fill=255)


def _blinds(draw, width, height, progress):
    # Partition the full height, including incomplete/odd-sized strips.
    strips = min(8, height)
    for index in range(strips):
        top = index * height // strips
        bottom = (index + 1) * height // strips
        count = int((bottom - top) * progress)
        if count:
            draw.rectangle((0, top, width - 1, top + count - 1), fill=255)


def _clock_sweep(draw, width, height, progress):
    # A clockwise sector starts at twelve o'clock and covers every corner.
    cx, cy = (width - 1) / 2, (height - 1) / 2
    radius = hypot(cx, cy) + 1
    draw.pieslice((cx - radius, cy - radius, cx + radius, cy + radius),
                  start=-90, end=-90 + 360 * progress, fill=255)


def _diagonal_wipe(draw, width, height, progress):
    # Normalize to each axis so the wipe traverses portrait and landscape alike.
    draw.polygon(((0, 0), (2 * width * progress, 0),
                  (0, 2 * height * progress)), fill=255)


def _soft_edge_wipe(draw, width, height, progress):
    # Move a feathered vertical edge left to right. One draw call per column,
    # not per pixel; the band is 15% of the frame width.
    feather = max(1, width * 0.15)
    edge = progress * (width + feather)
    for x in range(width):
        alpha = round(255 * max(0, min(1, (edge - x) / feather)))
        draw.line((x, 0, x, height - 1), fill=alpha)


_MASKS = dict(zip(REVEAL_NAMES, (_iris, _curtain, _diamond, _blinds,
                                 _clock_sweep, _diagonal_wipe, _soft_edge_wipe)))


class Reveal(Transition):
    """Reveal a frame (or its neighbor) with a deterministic geometric mask."""

    def __init__(self, duration=20, steps=Vars.GRID_X_STEP_WIDTH,
                 direction=Vars.TRANSITION_IN, useOther=False, name="Iris"):
        if name not in _MASKS:
            raise ValueError(f"Unknown reveal: {name!r}")
        super().__init__(duration=duration, steps=steps, direction=direction,
                         useOther=useOther, name=name)

    def display(self, image, width, height, otherImage=None, background="#000000"):
        if self.atEnd or Vars.EDITMODE or image is None:
            self.reset(Vars.NO_DIRECTION, active=False)
            return None

        self.reset(Vars.NO_DIRECTION, active=True)
        current = self._prepareRGBAImage(image)
        # Use the fitted image geometry, just as the existing transitions do.
        mask = Image.new("L", current.size)
        if self.step:
            _MASKS[self.name](ImageDraw.Draw(mask), *current.size,
                              self.step / self.steps)
        if self.direction == Vars.TRANSITION_OUT:
            mask = ImageChops.invert(mask)
        if self.useOther and otherImage is not None:
            base = self._prepareRGBAImage(otherImage)
        else:
            base = Image.new("RGBA", current.size, colorTuple(background) + (255,))
        current.putalpha(ImageChops.multiply(current.getchannel("A"), mask))
        return Image.alpha_composite(base, current)
