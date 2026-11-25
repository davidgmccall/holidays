"""Exhaustive compatibility checks for the derived playback phase."""
import itertools
import unittest
from unittest.mock import Mock

from element.display import DisplayElement, PlaybackPhase


class StateMatrixTests(unittest.TestCase):
    def setUp(self):
        self.element = DisplayElement()
        self.element.transIn = Mock(active=False)
        self.element.transOut = Mock(active=False)

    def test_all_flag_combinations_match_legacy_phase_resolution(self):
        for displayed, incoming, outgoing in itertools.product((False, True), repeat=3):
            with self.subTest(displayed=displayed, incoming=incoming, outgoing=outgoing):
                self.element.displayed = displayed
                self.element.transIn.active = incoming
                self.element.transOut.active = outgoing
                if not displayed:
                    expected = (PlaybackPhase.ENTERING if incoming else
                                PlaybackPhase.EXITING if outgoing else PlaybackPhase.SHOWING)
                else:
                    expected = PlaybackPhase.EXITING if outgoing else PlaybackPhase.COMPLETE
                self.assertIs(self.element.playbackPhase, expected)

    def test_overlapping_transitions_keep_incoming_phase(self):
        self.element.displayed = False
        self.element.transIn.active = True
        self.element.transOut.active = True
        self.assertIs(self.element.playbackPhase, PlaybackPhase.ENTERING)

    def test_displayed_element_with_active_incoming_and_outgoing_is_exiting(self):
        self.element.displayed = True
        self.element.transIn.active = True
        self.element.transOut.active = True
        self.assertIs(self.element.playbackPhase, PlaybackPhase.EXITING)

    def test_displayed_element_without_outgoing_is_complete(self):
        self.element.displayed = True
        self.element.transIn.active = True
        self.element.transOut.active = False
        self.assertIs(self.element.playbackPhase, PlaybackPhase.COMPLETE)


if __name__ == '__main__':
    unittest.main()
