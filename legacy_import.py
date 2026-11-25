"""Parsing and image preparation for the original colon-delimited playlists."""
import os
import re
from datetime import date
from time_utils import calendar_date
from PIL import Image


def records(stream):
    """Yield nonempty legacy records, preserving field order and syntax."""
    for line in stream:
        line = re.sub(r"^\s*$", "", re.sub(r"\s*#.*$", "", line))
        if line:
            yield line.strip().split(":")


def text_properties(fields):
    """Decode the legacy decimal/hex color convention and text duration."""
    def color(value):
        return "#%0.6X" % int(value, 10 if len(value) > 6 else 16)

    return dict(duration=int(fields[3]), foregroundColor=color(fields[1]),
                backgroundColor=color(fields[2]))


def countdown_date(value):
    try:
        return calendar_date(value)
    except (ValueError, TypeError, OverflowError):
        return date.today()


def prepare_image(fileName, playlist_name, size, bounds):
    """Load and center an image using the original legacy resizing rules."""
    image = Image.new("RGB", size, "#000000")
    if not os.path.isfile(fileName):
        dirname = os.path.dirname(playlist_name)
        if os.path.isfile("%s/%s" % (dirname, fileName)):
            fileName = "%s/%s" % (dirname, fileName)
    with Image.open(fileName) as sourceImage:
        insertImage = sourceImage.convert("RGB")
    iw, ih = insertImage.size

    # insertImage should be resized so that it
    # is not larger than the display
    (w, h) = bounds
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

    return image
