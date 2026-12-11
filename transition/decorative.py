"""Deterministic celebration overlays, with exact crossfade endpoints."""
from math import cos, pi, sin, tau

from PIL import Image, ImageDraw

from color import colorTuple
from global_vars import Vars
from transition.transition import Transition

_PALETTE = ((255, 205, 65), (255, 90, 125), (80, 210, 255), (130, 240, 145))


def _star(draw, x, y, radius, angle, color):
    points = []
    for i in range(10):
        r = radius * (1 if i % 2 == 0 else .42)
        a = angle + i * pi / 5
        points.append((x + r*cos(a), y + r*sin(a)))
    draw.polygon(points, fill=color)


def _starburst(draw, width, height, scale, p, alpha):
    for i in range(12):
        a = i * tau / 12
        x = width/2 + cos(a) * width * .48 * p
        y = height/2 + sin(a) * height * .48 * p
        _star(draw, x, y, scale * (.035 + .065*p), a + tau*p,
              (255, 210, 75, alpha))
    _star(draw, width/2, height/2, scale*.12*p, tau*p, (255, 245, 180, alpha))


def _fireworks(draw, width, height, scale, p, alpha):
    for i, (cx, cy) in enumerate(((.24,.30),(.73,.25),(.51,.66))):
        x, y = width*cx, height*cy
        radius = scale * (.04 + .24*p)
        for j in range(14):
            a = j*tau/14+i*.4
            start = radius*.58
            end = radius*(.82+.18*(j%3)/2)
            color = _PALETTE[(j+i)%len(_PALETTE)] + (alpha,)
            draw.line((x+start*cos(a), y+start*sin(a),
                       x+end*cos(a), y+end*sin(a)), fill=color,
                      width=max(1, round(scale*.009)))


def _confetti(draw, width, height, scale, p, alpha):
    for i in range(48):
        x = width*((i*37 % 101)/101) + scale*.045*sin(tau*p+i)
        y = height*((i*53 % 97)/97 + 1.15*p - .55)
        a = tau*p+i
        r = max(1, scale*.018)
        dx, dy = r*cos(a), r*sin(a)
        sx, sy = -.36*dy, .36*dx
        draw.polygon(((x-dx-sx,y-dy-sy),(x+dx-sx,y+dy-sy),
                      (x+dx+sx,y+dy+sy),(x-dx+sx,y-dy+sy)),
                     fill=_PALETTE[i%len(_PALETTE)] + (alpha,))


def _snowflake(draw, width, height, scale, p, alpha):
    for i, (cx, cy) in enumerate(((.18,.22),(.72,.18),(.48,.50),(.20,.78),(.80,.77))):
        x, y = cx*width, cy*height
        radius = scale*(.035+.14*p)
        color = (185, 235, 255, alpha)
        thickness = max(1, round(scale*.006))
        for j in range(6):
            a = j*tau/6 + i*.2 + p*.4
            dx, dy = cos(a), sin(a)
            draw.line((x,y,x+radius*dx,y+radius*dy), fill=color, width=thickness)
            for side in (-1,1):
                b = a + pi + side*pi/4
                bx, by = x+radius*.72*dx, y+radius*.72*dy
                draw.line((bx,by,bx+radius*.32*cos(b),by+radius*.32*sin(b)),
                          fill=color,width=thickness)


_EFFECTS = {'Starburst': _starburst, 'Fireworks': _fireworks,
            'Confetti': _confetti, 'Snowflake Sparkle': _snowflake}
DECORATIVE_NAMES = tuple(_EFFECTS)


def render_effect(name, old, new, progress):
    """No random state or retained frames; deterministic in either direction."""
    if progress <= 0:
        return old.copy()
    if progress >= 1:
        return new.copy()
    frame = Image.blend(old, new, progress)
    layer = Image.new('RGBA', frame.size)
    width, height = frame.size
    _EFFECTS[name](ImageDraw.Draw(layer), width, height, min(width,height),
                   progress, round(225*sin(pi*progress)))
    return Image.alpha_composite(frame, layer)


class Decorative(Transition):
    """Use the established serialized transition and playback contract."""

    def __init__(self, duration=30, steps=45, direction=Vars.TRANSITION_IN,
                 useOther=False, name='Starburst'):
        if name not in _EFFECTS:
            raise ValueError(f'Unknown decorative effect: {name!r}')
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
