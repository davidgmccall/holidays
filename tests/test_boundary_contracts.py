"""Regression tests for boundary contracts and rendering branches."""
import unittest
from datetime import date
from unittest.mock import Mock, patch
from types import SimpleNamespace
from PIL import Image
from element.display import DisplayElement
from element.image_display import ImageDisplayElement
from global_vars import Vars
from transition.fader import Fader
from transition.zoomer import Zoomer
from transition.falling_particles import FallingParticles
from time_utils import calendar_date
import undo_history


class BoundaryContracts(unittest.TestCase):
    def test_base_element_legacy_hooks(self):
        element = DisplayElement(data='original')
        self.assertIsNone(element.__getstate__())
        element.__setstate__('legacy')
        self.assertEqual(element.data, 'original')
        self.assertIsNone(element.setButtonImage(100, 50))
        self.assertEqual(element.getButton(None, 100, 50), 'Need To Override')

    def test_particle_base_requires_sprite_implementation(self):
        with self.assertRaises(NotImplementedError):
            FallingParticles()._makeParticle()

    def test_invalid_calendar_input(self):
        with self.assertRaises(TypeError):
            calendar_date(None)

    def test_redo_at_end_preserves_history(self):
        c = SimpleNamespace(undos=[(0, Vars.UNDO_CHANGE, 'a')], undosIndex=0,
                            displayElements=['a'], setDisplayElement=Mock())
        undo_history.redo(c)
        self.assertEqual(c.undosIndex, 0)
        self.assertEqual(c.displayElements, ['a'])
        c.setDisplayElement.assert_not_called()

    def test_native_size_image_and_transition_frames(self):
        size = (24, 24)
        red = Image.new('RGB', size, 'red')
        blue = Image.new('RGB', size, 'blue')
        with patch.multiple(Vars, DISPLAY_X_WIDTH=24, DISPLAY_Y_HEIGHT=24, EDITMODE=False):
            e = ImageDisplayElement(data=red)
            with patch.object(e, 'displayTransitionFrame', return_value=red) as render:
                self.assertIs(e.display(None), red)
                render.assert_called_once_with(None, red)
            fade = Fader(steps=4, useOther=True)
            self.assertEqual(fade.display(red, *size, blue).getpixel((0, 0)), (0, 0, 255, 255))
            zoom = Zoomer(steps=4)
            zoom.stepAnimationForward()
            frame = zoom.display(red, *size)
            self.assertEqual(frame.getpixel((0, 0)), (0, 0, 0))
            self.assertEqual(frame.getpixel((12, 12)), (255, 0, 0))
