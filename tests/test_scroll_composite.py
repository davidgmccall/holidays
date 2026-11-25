import unittest
from unittest.mock import patch
from PIL import Image
from global_vars import Vars
from transition.scroller import Scroller
from shift_image import shift_image

class ScrollCompositeTests(unittest.TestCase):
    def test_rgb_color_key_matches_original(self):
        size = (16, 12)
        image = Image.new('RGB', size)
        image.putdata([(i % 3, i % 5, i % 7) for i in range(192)])
        other = Image.new('RGB', size, 'blue')
        with patch.object(Vars, 'DISPLAY_X_WIDTH', 16), patch.object(Vars, 'DISPLAY_Y_HEIGHT', 12), patch.object(Vars, 'EDITMODE', False):
            for direction in (Vars.TRANSITION_IN, Vars.TRANSITION_OUT):
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1)):
                    t = Scroller(steps=4, direction=direction, xstep=dx, ystep=dy, useOther=True)
                    for step in range(4):
                        cur = 4-step if direction == Vars.TRANSITION_IN else step
                        expected = shift_image(image, int(dx*16*cur/4), int(dy*12*cur/4))
                        shifted = shift_image(other, -int(dx*16*(4-cur)/4), -int(dy*12*(4-cur)/4))
                        for y in range(12):
                            for x in range(16):
                                if expected.getpixel((x,y)) == (0,0,0):
                                    expected.putpixel((x,y), shifted.getpixel((x,y)))
                        t._Transition__step = step
                        actual = t.display(image, *size, otherImage=other)
                        self.assertEqual(expected.tobytes(), actual.tobytes())
