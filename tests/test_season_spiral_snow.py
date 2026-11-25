"""Headless regression coverage for seasonal selection and visual transitions."""
import json
import io
import contextlib
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

from global_vars import Vars
from seasons import Seasons, day_of_month, parse_date, ensure_datetime_list, HolidayDates
from transition.spiral import Spiral
from transition.snow import Snow


class SeasonCoverageTests(unittest.TestCase):
    def test_parse_date_formats(self):
        self.assertEqual(parse_date(' 12/25 ', year=2026), datetime(2026, 12, 25).date())
        self.assertEqual(parse_date('last Monday of May', year=2026), datetime(2026, 5, 25).date())
        self.assertEqual(parse_date('2nd Tuesday in November', year=2026), datetime(2026, 11, 10).date())
        self.assertEqual(parse_date('2026-04-05'), datetime(2026, 4, 5).date())

    def test_day_of_month(self):
        self.assertEqual(day_of_month(0, 1, 6, 2026).day, 1)
        self.assertEqual(day_of_month(0, 5, 6, 2026).day, 29)

    def test_date_validator(self):
        self.assertEqual(ensure_datetime_list('default'), [None])
        self.assertEqual(len(ensure_datetime_list(['default', '12/25'])), 2)
        self.assertIn('holiday', HolidayDates.model_validate({'holiday': {'dates': ['12/25']}}))

    def test_season_selection_with_default_and_actual(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'default.hol').write_text('')
            (root / 'holiday.hol').write_text('')
            payload = {
                '# comment': 'ignored',
                'default.hol': {'dates': 'default'},
                'missing.hol': {'dates': '01/01'},
                'holiday.hol': {'dates': ['12/24'], 'days': 2, 'actual': '12/25'},
            }
            config = root / 'seasons.json'
            config.write_text(json.dumps(payload))
            captured = io.StringIO()
            with patch.object(Seasons, 'print', return_value=''), contextlib.redirect_stdout(captured):
                seasons = Seasons(str(config))
            self.assertIn('Skipping: DOES NOT EXIST:', captured.getvalue())
            self.assertIn('missing.hol', captured.getvalue())
            self.assertEqual(seasons.get_file_name_and_actual('12/25')[0], str(root / 'holiday.hol'))
            self.assertEqual(seasons.get_file_name_and_actual('1/1'), (str(root / 'default.hol'), None))
            self.assertEqual(seasons.get_file_name_and_actual(datetime(2026, 12, 24))[0], str(root / 'holiday.hol'))
            with patch('seasons.CalendarDate') as mocked_datetime:
                mocked_datetime.today.return_value = datetime(2026, 12, 25).date()
                self.assertEqual(seasons.get_file_name_and_actual()[0], str(root / 'holiday.hol'))


class TransitionCoverageTests(unittest.TestCase):
    def setUp(self):
        self.width, self.height = 160, 160
        self.image = Image.new('RGB', (160, 160), '#cc2233')
        self.other = Image.new('RGB', (160, 160), '#2244cc')
        self.editmode = Vars.EDITMODE
        Vars.EDITMODE = False

    def tearDown(self):
        Vars.EDITMODE = self.editmode

    def test_spiral_draw_both_directions(self):
        for direction in (Vars.TRANSITION_IN, Vars.TRANSITION_OUT):
            for spiral_direction in (Vars.TRANSITION_IN, Vars.TRANSITION_OUT):
                with self.subTest(direction=direction, spiral_direction=spiral_direction):
                    effect = Spiral(steps=8, direction=direction, spiralDirection=spiral_direction)
                    effect._Transition__step = 4
                    output = effect.display(self.image, 160, 160)
                    self.assertEqual(output.mode, 'RGBA')
                    self.assertEqual(output.size, (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT))
                    self.assertIn('spiralDirection', effect._jsonPayload())

    def test_spiral_other_image_and_resize(self):
        for direction in (Vars.TRANSITION_IN, Vars.TRANSITION_OUT):
            effect = Spiral(steps=8, direction=direction, useOther=True)
            effect._Transition__step = 5
            result = effect.display(self.image, 160, 160, otherImage=self.other)
            self.assertEqual(result.size, (Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT))

    def test_spiral_serialization_formats(self):
        effect = Spiral(steps=8)
        state = effect.__getstate__()
        for value in (state, state[:7] + state[8:]):
            clone = Spiral()
            clone.__setstate__(value)
            self.assertEqual(clone._jsonPayload()['spiralDirection'], 'in')

    def test_spiral_no_image_or_edit_mode(self):
        effect = Spiral()
        self.assertIsNone(effect.display(None, 160, 160))
        Vars.EDITMODE = True
        self.assertIsNone(effect.display(self.image, 160, 160))

    def test_spiral_methods_draw_pixels(self):
        for method in ('spiralIn', 'spiralOut'):
            with self.subTest(method=method):
                effect = Spiral(steps=8)
                effect._Transition__step = 7
                canvas = Image.new('RGB', (160, 160))
                getattr(effect, method)(ImageDraw.Draw(canvas), 160, 160, (255, 255, 255))
                self.assertIsNotNone(canvas.getbbox())

    def test_snow_falling_and_accumulation(self):
        effect = Snow(steps=8)
        with patch('transition.snow.random.shuffle'), patch('transition.snow.random.randint', return_value=100):
            for _ in range(3):
                output = effect.display(self.image, 160, 160)
                self.assertEqual(output.size, (160, 160))
        self.assertTrue(effect._Snow__falling or effect._Snow__fallen)
        effect._Transition__step = effect.steps
        effect.reset(Vars.NO_DIRECTION, active=False)
        self.assertEqual(effect._Snow__falling, {})
        self.assertEqual(effect._Snow__fallen, {})

    def test_snow_existing_fallen_and_no_new_flakes(self):
        effect = Snow(steps=8)
        effect._Snow__fallen[(0, 0)] = True
        effect._Snow__falling[Vars.GRID_X_STEP_WIDTH] = 0
        with patch('transition.snow.random.randint', return_value=0):
            result = effect.display(self.image, 160, 160)
        self.assertEqual(result.size, (160, 160))
        self.assertIsNone(effect.display(None, 160, 160))

    def test_snow_state_and_edit_mode(self):
        effect = Snow()
        effect._Snow__fallen[(0, 0)] = True
        state = effect.__getstate__()
        clone = Snow()
        clone.__setstate__(state)
        self.assertEqual(clone._Snow__fallen, {})
        clone.setUseOther(True)
        Vars.EDITMODE = True
        self.assertIsNone(clone.display(self.image, 160, 160))


if __name__ == '__main__':
    unittest.main()
