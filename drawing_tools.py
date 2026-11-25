"""Pillow drawing operations, independent of the editor and Tkinter."""
from PIL import ImageDraw
from color import colorTuple


def point(image, x, y, color):
    image.load()[x, y] = colorTuple(color)


def adjust_point(image, x, y, adj):
    pixels = image.load()
    pixels[x, y] = colorTuple(tuple(int(min(c * adj, 255)) for c in pixels[x, y]))


def line(image, bounds, color):
    ImageDraw.Draw(image).line(bounds, fill=color, width=1)


def box(image, bounds, foreground, background=None):
    ImageDraw.Draw(image).rectangle(bounds, outline=foreground, fill=background)


def circle(image, bounds, foreground, background=None):
    x1, y1, x2, y2 = bounds
    bounds = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    ImageDraw.Draw(image).ellipse(
        bounds, outline=colorTuple(foreground),
        fill=colorTuple(background) if background is not None else None,
    )


def fill(image, x, y, color):
    color = colorTuple(color)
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
                        except IndexError:
                            pass
        except IndexError:
            pass

