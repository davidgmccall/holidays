"""Decorative frame geometry and playback regressions."""
import copy
import unittest
from unittest.mock import patch

from PIL import Image
from global_vars import Vars
from transition.decorative import DECORATIVE_NAMES, Decorative, render_effect


class DecorativeTests(unittest.TestCase):
    def test_geometry_and_exact_endpoints(self):
        for size in ((1,1),(1,9),(9,1),(73,91),(91,73)):
            old = Image.new('RGBA', size, '#102030')
            new = Image.new('RGBA', size, '#806040')
            for name in DECORATIVE_NAMES:
                with self.subTest(name=name,size=size):
                    self.assertEqual(render_effect(name, old,new,0).tobytes(),old.tobytes())
                    self.assertEqual(render_effect(name, old,new,1).tobytes(),new.tobytes())
                    for p in (.01,.25,.5,.75,.99):
                        frame = render_effect(name,old,new,p)
                        self.assertEqual(frame.size,size)
                        self.assertEqual(frame.mode,'RGBA')
                        self.assertEqual(frame.tobytes(),render_effect(name,old,new,p).tobytes())
        old = Image.new('RGBA',(150,180),'black')
        frames = [render_effect(n,old,old,.5).tobytes() for n in DECORATIVE_NAMES]
        self.assertEqual(len(set(frames)),len(DECORATIVE_NAMES))
        self.assertNotIn(old.tobytes(),frames)

    def test_playback_neighbor_reverse_and_copy(self):
        size=(73,91)
        old=Image.new('RGBA',size,'red');new=Image.new('RGBA',size,'blue')
        original=(old.tobytes(),new.tobytes())
        with patch.multiple(Vars,DISPLAY_X_WIDTH=size[0],DISPLAY_Y_HEIGHT=size[1],EDITMODE=False):
            for name in DECORATIVE_NAMES:
                incoming=Decorative(name=name,steps=4,useOther=True)
                outgoing=Decorative(name=name,steps=4,direction=Vars.TRANSITION_OUT,useOther=True)
                frames=[]
                for _ in range(4):
                    a=incoming.display(new,*size,old);b=outgoing.display(old,*size,new)
                    self.assertEqual(a.tobytes(),b.tobytes())
                    self.assertTrue(incoming.active);frames.append(a.tobytes())
                    incoming.stepAnimationForward();outgoing.stepAnimationForward()
                self.assertIsNone(incoming.display(new,*size,old));self.assertFalse(incoming.active)
                incoming.reset(Vars.BACKWARDS)
                for expected in reversed(frames):
                    self.assertEqual(incoming.display(new,*size,old).tobytes(),expected)
                    incoming.stepAnimationBackward()
                clone=copy.copy(outgoing);self.assertEqual(clone.step,0)
                self.assertEqual(clone.dumpJson(),outgoing.dumpJson())
        self.assertEqual((old.tobytes(),new.tobytes()),original)

    def test_disabled_background_and_invalid_name(self):
        with self.assertRaises(ValueError): Decorative(name='Missing')
        size=(10,12);current=Image.new('RGBA',(3,2),(255,0,0,0))
        neighbor=Image.new('RGBA',(4,6),(0,255,0,128))
        with patch.multiple(Vars,DISPLAY_X_WIDTH=10,DISPLAY_Y_HEIGHT=12,EDITMODE=False):
            effect=Decorative(steps=4)
            self.assertEqual(effect.display(current,*size,neighbor,'#102030').getpixel((0,0)),(16,32,48,255))
            effect.useOther=True
            self.assertEqual(effect.display(current,*size,None,'#102030').getpixel((0,0)),(16,32,48,255))
            self.assertEqual(effect.display(current,*size,neighbor,'#102030').getpixel((0,0)),(8,144,24,255))
            self.assertIsNone(effect.display(None,*size))
            with patch.object(Vars,'EDITMODE',True): self.assertIsNone(effect.display(current,*size))
            for steps in (0,-1): self.assertIsNone(Decorative(steps=steps).display(current,*size))
