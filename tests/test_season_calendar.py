"""Calendar parsing, year rollover, and seasonal playlist selection."""
import contextlib
import io
import tempfile
import unittest
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
from seasons import HolidayDate, Seasons, parse_date
from seasonal_scheduler import holiday_summary
from seasonal_fixtures import write_season_config


class SeasonalCalendarDateTests(unittest.TestCase):
    def test_validation_normalizes_legacy_inputs(self):
        value = HolidayDate(dates=[datetime(2026, 12, 24, 23, tzinfo=timezone(timedelta(hours=-7)))], actual='2026/12/25')
        self.assertEqual(value.dates, [date(2026, 12, 24)])
        self.assertEqual(value.actual, date(2026, 12, 25))
        self.assertEqual(value.model_dump(mode='json')['actual'], '2026-12-25')

    def test_leap_day_and_movable_holiday(self):
        self.assertEqual(parse_date('02/29', 2028), date(2028, 2, 29))
        self.assertEqual(parse_date('4th Thursday in November', 2026), date(2026, 11, 26))

    def test_real_calendar_summary_uses_local_day(self):
        season = Seasons.__new__(Seasons)
        season.month_day_path_dict = {'default': 'default.hol'}
        season.month_day_actual_dict = {}
        now = datetime(2026, 11, 26, 23, tzinfo=timezone(timedelta(hours=-7)))
        with contextlib.redirect_stdout(io.StringIO()):
            report = holiday_summary(season, now)
        self.assertIn('thanksgiving', report)
        self.assertEqual(season.get_file_name_and_actual(now.date()), ('default.hol', None))


class SeasonRolloverTests(unittest.TestCase):
    def test_year_change_and_adjacent_ranges(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            definitions = {
                'default.hol': {'dates': 'default'},
                'thanksgiving.hol': {'dates': '4th Thursday in November'},
                'newyear.hol': {'dates': '1/1', 'days': -2},
                'leap.hol': {'dates': '02/29'},
                'specific.hol': {'dates': ['2026/4/5']},
            }
            config = write_season_config(root, definitions)
            with patch.object(Seasons, 'print'):
                season = Seasons(config)
            for day, name, actual in [
                (date(2026,11,26), 'thanksgiving.hol', date(2026,11,26)),
                (date(2026,12,31), 'newyear.hol', date(2027,1,1)),
                (date(2027,11,26), 'default.hol', None),
                (date(2027,11,25), 'thanksgiving.hol', date(2027,11,25)),
                (date(2027,4,5), 'default.hol', None),
                (date(2028,2,29), 'leap.hol', date(2028,2,29)),
            ]:
                with self.subTest(day=day):
                    self.assertEqual(season.get_file_name_and_actual(day), (str(root/name), actual))
            self.assertIn('christmas', season.print(year=2050))


class ChineseNewYearPlaylistTests(unittest.TestCase):
    def test_year_specific_and_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('default.hol', 'chinese_new_year.hol',
                         'chinese_new_year_2027_ai.hol', 'chinese_new_year_2028_ai.hol'):
                (root / name).touch()
            config = write_season_config(root, {
                'default.hol': {'dates': 'default'},
                'chinese_new_year.hol': {'dates': ['2027/2/6', '2028/1/26', '2029/2/13'], 'days': -3},
            })
            with patch.object(Seasons, 'print'):
                seasons = Seasons(config)
            for day, name, actual in (
                (date(2027, 2, 3), 'chinese_new_year_2027_ai.hol', date(2027, 2, 6)),
                (date(2028, 1, 26), 'chinese_new_year_2028_ai.hol', date(2028, 1, 26)),
                (date(2029, 2, 13), 'chinese_new_year.hol', date(2029, 2, 13)),
                (date(2029, 2, 14), 'default.hol', None),
            ):
                with self.subTest(day=day):
                    self.assertEqual(seasons.get_file_name_and_actual(day), (str(root / name), actual))
            (root / 'chinese_new_year.hol').unlink()
            self.assertEqual(seasons.get_file_name_and_actual(date(2027, 2, 6))[0], str(root / 'chinese_new_year_2027_ai.hol'))
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(seasons.get_file_name_and_actual(date(2029, 2, 13))[0], str(root / 'default.hol'))
            self.assertIn(f'Skipping: DOES NOT EXIST: {root / "chinese_new_year.hol"} --- default', output.getvalue())

    def test_cli_year_selection(self):
        import contextlib
        import io
        from seasons import main

        dates = ['2026/2/17', '2027/2/6', '2028/1/26', '2029/2/13',
                 '2030/2/3', '2031/1/23', '2032/2/11', '2033/1/31',
                 '2034/2/19', '2035/2/8', '2036/1/28', '2037/2/15', '2038/2/4']
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ['default.hol', 'chinese_new_year.hol'] + [
                f'chinese_new_year_{year}_ai.hol' for year in range(2027, 2038)
            ]:
                (root / name).touch()
            config = write_season_config(root, {
                'default.hol': {'dates': 'default'},
                'chinese_new_year.hol': {'dates': dates},
            })
            for year in range(2026, 2039):
                with self.subTest(year=year), patch('sys.argv', ['seasons.py', str(config), '--year', str(year)]), contextlib.redirect_stdout(io.StringIO()) as output:
                    main()
                    name = f'chinese_new_year_{year}_ai.hol' if 2027 <= year <= 2037 else 'chinese_new_year.hol'
                    month, day = map(int, dates[year - 2026].split('/')[1:])
                    self.assertIn(f'chinese_new_year {month:02d}/{day:02d}: {root / name}', output.getvalue())


class CalendarInterfaceTests(unittest.TestCase):
    def test_absolute_paths_and_default_lookup(self):
        import contextlib
        import io
        import tempfile
        from pathlib import Path
        from seasons import Seasons, HolidayDates
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / 'default.hol'
            path.touch()
            definitions = HolidayDates.model_validate({str(path): {'dates': 'default'}, '#comment': 'ignored'})
            self.assertEqual(definitions[str(path)].dates, [None])
            season = Seasons.__new__(Seasons)
            season.full_season_path = str(Path(tmp) / 'seasons.json')
            season.month_day_path_dict = {}
            season.month_day_actual_dict = {}
            season.date_path_tuples = []
            season._parse(definitions)
            self.assertEqual(season.get_file_name_and_actual('unknown'), (str(path), None))
            self.assertIn(str(path), season.print(year=2026, num=None))

    def test_command_line_report(self):
        import contextlib
        import io
        import runpy
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = write_season_config(root, {'default.hol': {'dates': 'default'}})
            for args in ([], ['2026/1/1', '1']):
                with self.subTest(args=args), patch('sys.argv', ['seasons.py', str(config)] + args), contextlib.redirect_stdout(io.StringIO()) as output:
                    with self.assertRaises(SystemExit) as exc:
                        runpy.run_module('seasons', run_name='__main__')
                    self.assertIsNone(exc.exception.code)
                    self.assertIn('default.hol', output.getvalue())

    def test_cli_rejects_invalid_year_and_conflicting_start(self):
        from seasons import main
        for args, message in (
            (['--year', '1'], '--year must be between 2 and 9998'),
            (['--year', '9999'], '--year must be between 2 and 9998'),
            (['2026/1/1', '--year', '2027'], 'start date must be in --year'),
        ):
            with self.subTest(args=args), patch('sys.argv', ['seasons.py', 'unused.json'] + args), contextlib.redirect_stderr(io.StringIO()) as output:
                with self.assertRaises(SystemExit) as exc:
                    main()
                self.assertEqual(exc.exception.code, 2)
                self.assertIn(message, output.getvalue())

    def test_generic_chinese_new_year_as_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = write_season_config(root, {'chinese_new_year.hol': {'dates': 'default'}})
            (root / 'chinese_new_year.hol').touch()
            (root / 'chinese_new_year_2027_ai.hol').touch()
            with patch.object(Seasons, 'print'):
                season = Seasons(config, year=2027)
            self.assertEqual(season.get_file_name_and_actual(date(2027, 2, 6)), (str(root / 'chinese_new_year.hol'), None))
