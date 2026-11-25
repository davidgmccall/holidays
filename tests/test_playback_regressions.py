"""Phase 57: protect playlist completion, transition and configuration contracts."""
import unittest
from datetime import datetime
from unittest.mock import Mock
from PIL import Image
from playback_completion import should_advance_playlist
from element.image_display import ImageDisplayElement
from element.until_display import UntilDisplayElement
from transition_fixtures import transition_settings_fixture


class PlaybackRegressions(unittest.TestCase):
    def setUp(self):
        self.elements = (
            ImageDisplayElement(Image.new("RGB", (20, 30))),
            UntilDisplayElement(data=datetime(2026, 12, 25)),
        )
        self.canvas = Mock(width=20, height=30)
        self.canvas.getPrevImage.return_value = "previous"
        self.canvas.getNextImage.return_value = "next"
        self.canvas.getBackgroundColor.return_value = (0, 0, 0)

    def test_playlist_advances_only_on_none_not_falsey_frames(self):
        for frame in (False, 0, "", [], {}):
            with self.subTest(frame=frame):
                self.assertFalse(should_advance_playlist(object(), frame))
        self.assertTrue(should_advance_playlist(object(), None))

    def test_completed_elements_advance_and_reset_restores_initial_state(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.displayed = True
                self.assertTrue(should_advance_playlist(element, element.display(self.canvas)))
                element.reset()
                self.assertEqual(element.displayed, element.initiallyDisplayed)
                self.assertFalse(element.transOut.active)

    def test_incoming_transition_receives_previous_frame(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=True, isNone=False)
                element.transIn.display.return_value = "incoming"
                element.transOut = Mock(active=False, isNone=True)
                element.displayed = False
                self.assertEqual(element.displayTransitionFrame(self.canvas, "image"), "incoming")
                self.assertEqual(element.transIn.display.call_args.args[3], "previous")

    def test_outgoing_transition_receives_next_frame(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False, isNone=True)
                element.transOut = Mock(active=True, isNone=False)
                element.transOut.display.return_value = "outgoing"
                element.displayed = True
                self.assertEqual(element.displayTransitionFrame(self.canvas, "image"), "outgoing")
                self.assertEqual(element.transOut.display.call_args.args[3], "next")

    def test_missing_outgoing_frame_signals_completion_only_when_displayed(self):
        for element in self.elements:
            with self.subTest(element=type(element).__name__):
                element.transIn = Mock(active=False, isNone=True)
                element.transOut = Mock(active=True, isNone=False)
                element.transOut.display.return_value = None
                element.displayed = False
                self.assertEqual(element.displayTransitionFrame(self.canvas, "image"), "image")
                element.displayed = True
                self.assertIsNone(element.displayTransitionFrame(self.canvas, "image"))

    def test_invalid_transition_settings_leave_gui_and_presets_untouched(self):
        Display, _, _ = transition_settings_fixture()
        display = Display.__new__(Display)
        display.transInMenu = Mock()
        display.transOutMenu = Mock()
        display.callDisplayElementFunc = Mock()
        for method, value in (("setTransInDuration", -1),
                              ("setTransOutDuration", True),
                              ("setTransInSteps", 1.5),
                              ("setTransOutSteps", "2")):
            with self.subTest(method=method), self.assertRaises(ValueError):
                getattr(display, method)(value)
        display.callDisplayElementFunc.assert_not_called()
        display.transInMenu.entryconfigure.assert_not_called()
        display.transOutMenu.entryconfigure.assert_not_called()

    def test_signed_and_zero_internal_steps_remain_supported(self):
        Display, _, _ = transition_settings_fixture()
        display = Display.__new__(Display)
        display.transInMenu = Mock()
        display.transOutMenu = Mock()
        display.callDisplayElementFunc = Mock()
        for step in (-4, 0, 5):
            with self.subTest(step=step):
                display.setTransInSteps(step, passToDisplayElement=False)
                display.setTransOutSteps(step, passToDisplayElement=False)
                self.assertEqual(display.transInSteps, step)
                self.assertEqual(display.transOutSteps, step)
        display.callDisplayElementFunc.assert_not_called()


if __name__ == "__main__":
    unittest.main()
