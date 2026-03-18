import math


def colorString(color):
    if isinstance(color, bytes):
        color = color.decode("utf-8")
    if isinstance(color, str):
        return color

    return "#%02X%02X%02X" % (color[0], color[1], color[2])


def colorTuple(color):
    if isinstance(color, bytes):
        color = color.decode("utf-8")
    if isinstance(color, str):
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:], 16)
        return (r, g, b)

    return color


def colorLED(color):
    tupleColor = colorTuple(color)
    scaled = list(tupleColor)
    m = 255.0
    # for i in range(len(scaled)):
    #     c = scaled[i]
    for c in scaled:
        if c == 0:
            m = min(m, 255.0)
        else:
            m = min(m, 255.0 / c)
    return tuple([min(int(c * m), 255) for c in tupleColor])


# RGB 0 to 255
# HSL 0.0 to 1.0
def colorRGBtoHSL(color):
    (r, g, b) = [x / 255.0 for x in colorTuple(color)]
    rgbMax = max(r, g, b)
    rgbMin = min(r, g, b)
    (h, s, l) = (0.0, 0.0, (rgbMax + rgbMin) / 2.0)
    if rgbMax == rgbMin:
        h = s = 0.0
    else:
        d = (rgbMax - rgbMin) * 1.0
        if l > 0.5:
            s = d / (s - rgbMax - rgbMin)
        else:
            s = d / (rgbMax + rgbMin)

        if rgbMax == r:
            h = (g - b) / d
            if g < b:
                h += 6.0
        elif rgbMax == g:
            h = (b - r) / d + 2.0
        elif rgbMax == b:
            h = (r - g) / d + 4.0
        h /= 6.0
    return (h, s, l)


# RGB 0 to 255
# HSL 0.0 to 1.0
def colorHSLtoRGB(color):
    (h, s, l) = color

    if s == 0:
        r = g = b = l  # achromatic
    else:

        def hue2rgb(p, q, t):
            if t < 0:
                t += 1
            if t > 1:
                t -= 1
            if t < 1.0 / 6.0:
                return p + (q - p) * 6.0 * t
            if t < 0.5:
                return q
            if t < 2.0 / 3.0:
                return p + (q - p) * (2.0 / 3.0 - t) * 6.0
            return p

        if l < 0.5:
            q = l * (1 + s)
        else:
            q = l + s - l * s

        p = 2.0 * l - q

        r = hue2rgb(p, q, h + 1.0 / 3.0)
        g = hue2rgb(p, q, h)
        r = hue2rgb(p, q, h - 1.0 / 3.0)

    return tuple([int(x * 255) for x in (r, g, b)])


# RGB 0 to 255
# HSV 0.0 to 1.0
def colorRGBtoHSV(color):
    (r, g, b) = [x / 255.0 for x in colorTuple(color)]
    rgbMax = max(r, g, b)
    rgbMin = min(r, g, b)
    (h, s, v) = (0.0, 0.0, rgbMax)
    d = (rgbMax - rgbMin) * 1.0

    if rgbMax == 0:
        s = 0.0
    else:
        s = d / rgbMax

    if rgbMax == rgbMin:
        h = 0.0
    else:
        if rgbMax == r:
            h = (g - b) / d
            if g < b:
                h += 6.0
        elif rgbMax == g:
            h = (b - r) / d + 2.0
        elif rgbMax == b:
            h = (r - g) / d + 4.0
        h /= 6.0
    return (h, s, v)


# RGB 0 to 255
# HSV 0.0 to 1.0
def colorHSVtoRGB(color):
    (h, s, v) = color
    i = math.floor(h * 6.0)
    f = h * 6.0 - i
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    m = i % 6
    if m == 0:
        r = v
        g = t
        b = p
    elif m == 1:
        r = q
        g = v
        b = p
    elif m == 2:
        r = p
        g = v
        b = t
    elif m == 3:
        r = p
        g = q
        b = v
    elif m == 4:
        r = t
        g = p
        b = v
    elif m == 5:
        r = v
        g = p
        b = q

    return tuple([int(x * 255) for x in (r, g, b)])


def hsvPaletteColor(hIndex, vIndex, hValue, sRange, vRange):
    h = hValue
    s = (sRange[1] - sRange[0]) * (
        int(hIndex[0] / 6.0) * 6.0 / (hIndex[1] - 1)
    ) + sRange[0]
    v = (vRange[1] - vRange[0]) * (
        int(vIndex[0] / 8.0) * 8.0 / (vIndex[1] - 1)
    ) + vRange[0]
    return colorString(colorHSVtoRGB((h, s, v)))


def contrastColor(color):
    if isinstance(color, str):
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
    else:
        r, g, b = color[:3]

    grey = r * 0.21 + b * 0.72 + g * 0.07

    if grey >= 128:
        retVal = "#000000"
    else:
        retVal = "#FFFFFF"

    return retVal
