"""Calendar limits and native-size spiral rendering regression tests."""
import unittest
from datetime import date, datetime
from unittest.mock import patch

from PIL import Image, ImageDraw
from element.until_display import UntilDisplayElement
from global_vars import Vars
from transition.spiral import Spiral


class CalendarBoundaryTests(unittest.TestCase):
    def test_no_representable_future_occurrence(self):
        element = UntilDisplayElement(data=datetime(2024, 2, 29))
        with self.assertRaisesRegex(ValueError, 'Could not find next holiday occurrence'):
            element.getDaysUntil(date.max)
        self.assertEqual(element.getDaysUntil(date(9996, 2, 29)), 0)


class SpiralBoundaryTests(unittest.TestCase):
    def test_native_size_compositing(self):
        size = (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT)
        image = Image.new('RGB', size, 'red')
        other = Image.new('RGB', size, 'blue')
        with patch.object(Vars, 'EDITMODE', False):
            effect = Spiral(steps=8, useOther=True)
            effect._Transition__step = 4
            result = effect.display(image, *size, otherImage=other)
        self.assertEqual(result.size, size)
        self.assertEqual(result.mode, 'RGBA')
        self.assertIn((255, 0, 0, 255), [color for _, color in result.getcolors(2)])
        self.assertIn((0, 0, 255, 255), [color for _, color in result.getcolors(2)])

    def test_single_row_inward_spiral(self):
        size = (Vars.GRID_X_STEP_WIDTH * 4, Vars.GRID_Y_STEP_HEIGHT)
        image = Image.new('RGB', size)
        effect = Spiral(steps=4)
        effect._Transition__step = 4
        effect.spiralIn(ImageDraw.Draw(image), *size, (255, 255, 255))
        self.assertEqual(image.getbbox(), (0, 0, *size))

    def test_outward_spiral_partial_row(self):
        size = (160, 160)
        image = Image.new('RGB', size)
        effect = Spiral(steps=16)
        effect._Transition__step = 3
        effect.spiralOut(ImageDraw.Draw(image), *size, (255, 255, 255))
        self.assertIsNotNone(image.getbbox())
        self.assertEqual(image.getpixel((0, 0)), (0, 0, 0))

    def test_outward_spiral_stops_drawing_at_reveal_limit(self):
        from unittest.mock import Mock
        draw = Mock()
        effect = Spiral(steps=16)
        effect._Transition__step = 2
        effect.spiralOut(draw, 160, 160, (255, 255, 255))
        self.assertEqual(draw.rectangle.call_count, 2)

    def test_grid_coordinates_visit_every_cell_once(self):
        for columns in range(1, 30):
            for rows in range(1, 30):
                cells = list(Spiral._gridCoordinates(columns, rows))
                self.assertEqual(len(cells), columns * rows)
                self.assertEqual(set(cells), {(x, y) for x in range(columns) for y in range(rows)})

    def test_spiral_partial_frames_cover_exact_cells(self):
        for dx, dy in [(40, 40), (20, 40), (40, 20)]:
            with patch.object(Vars, 'GRID_X_STEP_WIDTH', dx), patch.object(Vars, 'GRID_Y_STEP_HEIGHT', dy):
                for width, height in [(560, 1000), (161, 159), (160, 40), (40, 160), (1, 1)]:
                    columns, rows = (width + dx - 1) // dx, (height + dy - 1) // dy
                    total = columns * rows
                    for method in ('spiralIn', 'spiralOut'):
                        previous = set()
                        for step in range(-1, 9):
                            image = Image.new('L', (width, height))
                            effect = Spiral(steps=8)
                            effect._Transition__step = step
                            getattr(effect, method)(ImageDraw.Draw(image), width, height, 255)
                            cells = {(x, y) for x in range(columns) for y in range(rows) if image.getpixel((x * dx, y * dy))}
                            self.assertEqual(len(cells), max(0, step * total // 8))
                            self.assertTrue(previous <= cells)
                            area = sum(min(dx, width-x*dx)*min(dy, height-y*dy) for x,y in cells)
                            self.assertEqual(image.histogram()[255], area)
                            previous = cells

    def test_completed_spiral_covers_every_pixel(self):
        for grid in [(40, 40), (20, 40), (40, 20)]:
            with patch.object(Vars, 'GRID_X_STEP_WIDTH', grid[0]), patch.object(Vars, 'GRID_Y_STEP_HEIGHT', grid[1]):
                for size in [(560, 1000), (161, 159), (160, 40), (40, 160), (81, 123), (1, 1)]:
                    for method in ('spiralIn', 'spiralOut'):
                        with self.subTest(grid=grid, size=size, method=method):
                            image = Image.new('L', size)
                            effect = Spiral(steps=8)
                            effect._Transition__step = 8
                            getattr(effect, method)(ImageDraw.Draw(image), *size, 255)
                            self.assertEqual(image.getextrema(), (255, 255))
