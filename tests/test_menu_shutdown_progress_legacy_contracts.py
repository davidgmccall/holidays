"""Idempotent menu registration and controller boundary contracts."""
import unittest
from unittest.mock import Mock
from display import Display
from element.video_display import VideoDisplayElement
from transition.transition import Transition
from global_vars import Vars


class BranchContracts(unittest.TestCase):
    def test_menu_registration_is_idempotent(self):
        for name in ('NewText', 'AddText', 'NewUntil', 'AddUntil', 'AddImage', 'SetText', 'SetUntil'):
            with self.subTest(menu=name):
                c = Display.__new__(Display)
                attr = name[0].lower() + name[1:] + 'ParentMenu'
                setattr(c, attr, None)
                c.fontText = 'font'
                c.setFontText = Mock()
                first, second = Mock(), Mock()
                register = getattr(c, 'add' + name + 'Menu')
                register(first)
                register(second)
                self.assertIs(getattr(c, attr), first)
                second.add_command.assert_not_called()
                self.assertEqual(first.add_command.call_count, 2 if name == 'SetUntil' else 1)

    def test_shutdown_check_does_not_reschedule_during_shutdown(self):
        c = Display.__new__(Display)
        c.root = Mock()
        c.quit = Mock()
        c._shutdown_requested = False
        c._shutting_down = True
        c._checkShutdown()
        c.root.after.assert_not_called()
        c.quit.assert_not_called()
        self.assertIsNone(c._shutdown_check_job)

    def test_unchanged_video_progress_does_not_reconfigure(self):
        c = Display.__new__(Display)
        c.menuShown = True
        c.videoProgress = Mock()
        c.videoProgress.winfo_manager.return_value = 'place'
        c.videoProgress.cget.return_value = 'Video (1: 5 of 10)'
        v = Mock(spec=VideoDisplayElement)
        v.currentRepeat, v.curIndex, v.startIndex, v.stopIndex = 0, 5, 0, 10
        c._updateVideoProgress(v)
        c.videoProgress.configure.assert_not_called()
        c.videoProgress.place.assert_not_called()

    def test_legacy_bytes_transition_name_is_decoded(self):
        t = Transition()
        t.__setstate__((5, 10, b'Legacy', False, 3, False, Vars.TRANSITION_IN, False))
        self.assertEqual(t.name, 'Legacy')
        self.assertEqual(t.step, 0)
