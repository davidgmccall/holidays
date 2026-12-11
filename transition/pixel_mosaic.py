"""Deterministic pixel, mosaic and optical transitions using Pillow."""
from PIL import Image, ImageDraw, ImageFilter

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition


def _pixelate(old, new, progress):
    width, height = old.size
    strength = 1 - abs(2 * progress - 1)
    block = 1 + round(min(width, height) * 0.20 * strength)
    small = (max(1, (width + block - 1) // block),
             max(1, (height + block - 1) // block))
    frame = Image.blend(old, new, progress)
    return frame.resize(small, Image.Resampling.NEAREST).resize(old.size, Image.Resampling.NEAREST)


def _bounds(length, count):
    count = min(length, count)
    return [(index * length // count, (index + 1) * length // count)
            for index in range(count)]


def _mosaic(old, new, progress):
    """A diagonal cascade of average-color tiles, then restored detail."""
    width, height = old.size
    result = old.copy()
    columns, rows = _bounds(width, 6), _bounds(height, 6)
    for row, (top, bottom) in enumerate(rows):
        for column, (left, right) in enumerate(columns):
            delay = 0.38 * (row + column) / max(1, len(rows) + len(columns) - 2)
            phase = max(0.0, min(1.0, (progress - delay) / 0.62))
            box = (left, top, right, bottom)
            before, after = old.crop(box), new.crop(box)
            if phase <= 0.5:
                coarse = after.resize((1, 1), Image.Resampling.BOX).resize(after.size, Image.Resampling.NEAREST)
                tile = Image.blend(before, coarse, 2 * phase)
            else:
                # Refine each tile in successive, area-averaged subdivisions.
                count = 2 ** int(6 * (phase - 0.5))
                small = (min(count, after.width), min(count, after.height))
                coarse = after.resize(small, Image.Resampling.BOX).resize(after.size, Image.Resampling.NEAREST)
                tile = Image.blend(coarse, after, 2 * phase - 1)
            result.paste(tile, (left, top))
    return result


_BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def _ordered_dither(old, new, progress):
    width, height = old.size
    level = int(16 * progress)
    rows = [(bytes(255 * (threshold < level) for threshold in row) * ((width + 3) // 4))[:width]
            for row in _BAYER]
    data = (b''.join(rows) * ((height + 3) // 4))[:width * height]
    return Image.composite(new, old, Image.frombytes('L', old.size, data))


def _diamond_mosaic(old, new, progress):
    width, height = old.size
    spacing = max(1, min(width, height) // 8)
    radius = round(spacing * progress)
    mask = Image.new('L', old.size)
    draw = ImageDraw.Draw(mask)
    for row, y in enumerate(range(0, height + spacing, spacing)):
        for x in range(-spacing + (row % 2) * spacing, width + spacing, 2 * spacing):
            draw.polygon(((x, y - radius), (x + radius, y),
                          (x, y + radius), (x - radius, y)), fill=255)
    return Image.composite(new, old, mask)


def _radial_mosaic(old, new, progress):
    width, height = old.size
    tiles = [(left, top, right, bottom)
             for top, bottom in _bounds(height, 10)
             for left, right in _bounds(width, 10)]
    # Normalize distances so non-square displays do not favor one axis.
    tiles.sort(key=lambda box: ((box[0] + box[2] - width) * height) ** 2
               + ((box[1] + box[3] - height) * width) ** 2)
    result = old.copy()
    for box in tiles[:int(len(tiles) * progress)]:
        result.paste(new.crop(box), box[:2])
    return result


def _blur(old, new, progress):
    radius = min(old.size) * 0.08 * (1 - abs(2 * progress - 1))
    return Image.blend(old, new, progress).filter(ImageFilter.GaussianBlur(radius))


def _zoom(image, scale):
    width, height = image.size
    crop_width = max(1, round(width / scale))
    crop_height = max(1, round(height / scale))
    left, top = (width - crop_width) // 2, (height - crop_height) // 2
    return image.crop((left, top, left + crop_width, top + crop_height)).resize(
        image.size, Image.Resampling.BILINEAR)


def _focus(old, new, progress):
    width, height = old.size
    strength = 1 - abs(2 * progress - 1)
    before = _zoom(old, 1 + 0.18 * progress)
    after = _zoom(new, 1 + 0.18 * (1 - progress))
    return Image.blend(before, after, progress).filter(
        ImageFilter.GaussianBlur(min(width, height) * 0.04 * strength))


PIXEL_MOSAIC_EFFECTS = {
    'Pixelate': _pixelate,
    'Mosaic': _mosaic,
    'Ordered Dither': _ordered_dither,
    'Diamond Mosaic': _diamond_mosaic,
    'Radial Mosaic': _radial_mosaic,
    'Blur': _blur,
    'Focus': _focus,
}
PIXEL_MOSAIC_NAMES = tuple(PIXEL_MOSAIC_EFFECTS)


def render_effect(name, old, new, progress):
    """Return exact endpoints; intermediate effects are deterministic."""
    if progress <= 0:
        return old.copy()
    if progress >= 1:
        return new.copy()
    return PIXEL_MOSAIC_EFFECTS[name](old, new, progress)


class PixelMosaic(Transition):
    """Serializable effect with the established transition playback contract."""

    def __init__(self, duration=30, steps=45, direction=Vars.TRANSITION_IN,
                 useOther=False, name='Pixelate'):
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
