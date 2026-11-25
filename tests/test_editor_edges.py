"""Ensure individual editor control failures do not interrupt synchronization."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call

from element_editor import sync_editor
from time_utils import calendar_date
from datetime import date


class EditorEdgeTests(unittest.TestCase):
    def test_failed_controls_are_reported_and_remaining_controls_updated(self):
        controller = Mock(animate=False)
        controller.fontAntiAliasing.set.side_effect = RuntimeError('control unavailable')
        controller.setDuration.side_effect = RuntimeError('duration unavailable')
        controller.setFontText.side_effect = RuntimeError('text unavailable')
        element = SimpleNamespace(data='Holiday', antiAliasing=True,
                                  foregroundColor='red', backgroundColor='blue',
                                  getDuration=lambda: 100)
        report = Mock()
        sync_editor(controller, element, report)
        self.assertEqual(report.call_args_list, [call('setFontText'),
                         call('fontAntiAliasing'), call('setDuration')])
        controller.setForegroundColor.assert_called_once_with('red', passToDisplayElement=False)
        controller.setBackgroundColor.assert_called_once_with('blue', passToDisplayElement=False)
        controller.setAdjHeightText.assert_called_once_with(0, passToDisplayElement=False)

    def test_calendar_date_accepts_legacy_full_slash_date(self):
        self.assertEqual(calendar_date(' 11/24/2026 '), date(2026, 11, 24))
