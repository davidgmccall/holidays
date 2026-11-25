"""Tests for small, otherwise uncovered utility modules and exception reporting."""
import contextlib
import io
import re
import unittest
from unittest.mock import patch

from common_factors import cf
from regexp import RegexEqual
import print_exception as errors
from global_vars import Vars


class CommonFactorsTests(unittest.TestCase):
    def test_common_factors(self):
        self.assertEqual(cf(12, 18), [1, 2, 3, 6])
        self.assertEqual(cf(7, 13), [1])

    def test_zero_and_negative_inputs(self):
        self.assertEqual(cf(0, 12), [])
        self.assertEqual(cf(-3, 12), [])
        self.assertEqual(cf(1, 1), [1])


class RegexEqualTests(unittest.TestCase):
    def test_matching_pattern_records_match(self):
        value = RegexEqual('Hello 2026')
        self.assertTrue(value == r'\d{4}')
        self.assertEqual(value.match.group(), '2026')

    def test_failed_pattern_clears_match(self):
        value = RegexEqual('Holiday')
        self.assertTrue(value == 'Holiday')
        self.assertFalse(value == r'\d+')
        self.assertIsNone(value.match)


class PrintExceptionTests(unittest.TestCase):
    def setUp(self):
        self.old_debug = Vars.DEBUG
        self.old_trace = Vars.TRACE
        self.old_ignore = Vars.IGNORE
        self.old_count = errors.print_exception_count
        Vars.DEBUG = True
        Vars.TRACE = False
        Vars.IGNORE = []
        errors.print_exception_count = 0

    def tearDown(self):
        Vars.DEBUG = self.old_debug
        Vars.TRACE = self.old_trace
        Vars.IGNORE = self.old_ignore
        errors.print_exception_count = self.old_count

    @staticmethod
    def _raise_error():
        raise ValueError('sample failure')

    def _report(self, *args):
        try:
            self._raise_error()
        except ValueError:
            with contextlib.redirect_stdout(io.StringIO()) as captured:
                errors.print_exception(*args)
        return captured.getvalue()

    def test_debug_report_includes_exception_and_arguments(self):
        output = self._report()
        self.assertIn('Exception:', output)
        self.assertIn('sample failure', output)
        self.assertEqual(errors.print_exception_count, 0)

    def test_debug_disabled_suppresses_report(self):
        Vars.DEBUG = False
        self.assertEqual(self._report(), '')
        self.assertEqual(errors.print_exception_count, 0)

    def test_ignored_function_suppresses_report(self):
        Vars.IGNORE = ['_report']
        self.assertEqual(self._report(), '')

    def test_named_function_report(self):
        output = self._report('_raise_error')
        self.assertIn('<_raise_error>', output)

    def test_trace_printing_is_optional(self):
        Vars.TRACE = True
        with patch.object(errors.traceback, 'print_stack') as stack:
            self._report()
        stack.assert_called_once()

    def test_repeated_exception_exits(self):
        errors.print_exception_count = 1
        with self.assertRaises(SystemExit) as raised:
            self._report()
        self.assertEqual(raised.exception.code, 69)

    def test_error_in_reporter_exits_with_66(self):
        Vars.IGNORE = None
        with self.assertRaises(SystemExit) as raised:
            self._report()
        self.assertEqual(raised.exception.code, 66)

class SeasonPrintTests(unittest.TestCase):
    """Exercise the calendar report without touching the user's holiday files."""

    def test_calendar_report_and_limits(self):
        from datetime import datetime
        from seasons import Seasons
        season = Seasons.__new__(Seasons)
        season.month_day_path_dict = {'default': 'default.hol', '01/01': 'newyear.hol'}
        season.month_day_actual_dict = {'01/01': datetime(2026, 1, 1)}
        with contextlib.redirect_stdout(io.StringIO()) as output:
            report = season.print(year=2026, start=datetime(2026, 1, 1), num=2)
        self.assertIn('new_year', report)
        self.assertIn('newyear.hol', report)
        self.assertEqual(output.getvalue(), report)
        self.assertLessEqual(len(report.splitlines()), 2)

    def test_calendar_report_skips_before_start_and_zero_limit(self):
        from datetime import datetime
        from seasons import Seasons
        season = Seasons.__new__(Seasons)
        season.month_day_path_dict = {'default': 'default.hol'}
        season.month_day_actual_dict = {}
        with contextlib.redirect_stdout(io.StringIO()):
            report = season.print(year=2026, start=datetime(2026, 12, 31), num=0)
        self.assertEqual(report, '')
