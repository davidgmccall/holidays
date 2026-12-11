"""Moving-panel transitions using clipped Pillow operations, without pixel loops."""
from PIL import Image, ImageEnhance

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition


def _push(old, new, p):
    w, _ = old.size
    offset = round(w * p)
    result = new.copy()
    result.paste(old, (-offset, 0))
    result.paste(new, (w - offset, 0))
    return result


def _split(old, new, p):
    """Top and bottom halves translate vertically away from each other."""
    w, h = old.size
    mid = h // 2
    result = new.copy()
    result.paste(old.crop((0, 0, w, mid)), (0, -round(mid * p)))
    result.paste(old.crop((0, mid, w, h)), (0, mid + round((h - mid) * p)))
    return result


def _panel(result, old, box, x, width, shade=1.0):
    """Compress a panel horizontally; zero-width panels are invisible."""
    if width > 0:
        panel = old.crop(box).resize((width, box[3] - box[1]), Image.Resampling.BILINEAR)
        if shade != 1.0:
            panel = ImageEnhance.Brightness(panel).enhance(shade)
        result.paste(panel, (x, box[1]))


def _barn_doors(old, new, p):
    w, h = old.size
    mid = w // 2
    result = new.copy()
    left = round(mid * (1 - p))
    right = round((w - mid) * (1 - p))
    _panel(result, old, (0, 0, mid, h), 0, left)
    _panel(result, old, (mid, 0, w, h), w - right, right)
    return result


def _strips(length, count):
    """Partition even tiny and odd-sized displays without empty strips."""
    count = min(length, count)
    return [(i * length // count, (i + 1) * length // count) for i in range(count)]


def _blinds(old, new, p):
    w, h = old.size
    result = new.copy()
    for i, (top, bottom) in enumerate(_strips(h, 8)):
        offset = round(w * p) * (-1 if i % 2 else 1)
        result.paste(old.crop((0, top, w, bottom)), (offset, top))
    return result


def _page_turn(old, new, p):
    """A lightweight shaded 2-D page fold (not a 3-D curl)."""
    w, h = old.size
    result = new.copy()
    remaining = round(w * (1 - p))
    fold = min(remaining, round(w * 0.24 * 4 * p * (1 - p)))
    flat = remaining - fold
    result.paste(old.crop((0, 0, flat, h)), (0, 0))
    _panel(result, old, (flat, 0, w, h), flat, fold, 1 - 0.45 * p)
    return result


def _accordion(old, new, p):
    w, h = old.size
    result = new.copy()
    for i, (left, right) in enumerate(_strips(w, 8)):
        width = round((right - left) * (1 - p))
        x = right - width if i % 2 else left
        shade = 1 - 0.3 * p if i % 2 else 1.0
        _panel(result, old, (left, 0, right, h), x, width, shade)
    return result


def _tile_slide(old, new, p):
    w, h = old.size
    result = new.copy()
    for row, (top, bottom) in enumerate(_strips(h, 4)):
        for col, (left, right) in enumerate(_strips(w, 4)):
            # Clip within the tile so a moving tile cannot overwrite its neighbor.
            tile = result.crop((left, top, right, bottom))
            offset = round((right - left) * p) * (-1 if (row + col) % 2 else 1)
            tile.paste(old.crop((left, top, right, bottom)), (offset, 0))
            result.paste(tile, (left, top))
    return result


MOTION_EFFECTS = {
    "Push": _push,
    "Split": _split,
    "Barn Doors": _barn_doors,
    "Sliding Blinds": _blinds,
    "Page Turn": _page_turn,
    "Accordion": _accordion,
    "Tile Slide": _tile_slide,
}
MOTION_NAMES = tuple(MOTION_EFFECTS)


class Motion(Transition):
    """A named, serializable effect with the usual transition lifecycle."""

    def __init__(self, duration=30, steps=45, direction=Vars.TRANSITION_IN,
                 useOther=False, name="Push"):
        super().__init__(duration=duration, steps=steps, direction=direction,
                         useOther=useOther, name=name)

    def display(self, image, width, height, otherImage=None, background="#000000"):
        if self.atEnd or Vars.EDITMODE or image is None:
            self.reset(Vars.NO_DIRECTION, active=False)
            return None
        self.reset(Vars.NO_DIRECTION, active=True)
        current = self._prepareRGBAImage(image)
        blank = Image.new("RGBA", current.size, colorTuple(background) + (255,))
        current = Image.alpha_composite(blank, current)
        other = blank
        if self.useOther and otherImage is not None:
            other = Image.alpha_composite(blank, self._prepareRGBAImage(otherImage))
        old, new = (other, current) if self.direction == Vars.TRANSITION_IN else (current, other)
        return MOTION_EFFECTS[self.name](old, new, self.step / self.steps)
