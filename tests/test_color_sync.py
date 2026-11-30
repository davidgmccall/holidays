"""Headless regression coverage for color helpers and display synchronization."""
import os
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import Mock, patch

import color
from syncer import syncer as sync_module
from global_vars import Vars


class ColorCoverageTests(unittest.TestCase):
    def test_color_strings_and_tuples(self):
        self.assertEqual(color.colorString((1, 2, 255)), "#0102FF")
        self.assertEqual(color.colorString(b"#A0B1C2"), "#A0B1C2")
        self.assertEqual(color.colorTuple("#A0B1C2"), (160, 177, 194))
        self.assertEqual(color.colorTuple(b"#010203"), (1, 2, 3))
        self.assertEqual(color.colorTuple((2, 3, 4)), (2, 3, 4))

    def test_led_scaling(self):
        self.assertEqual(color.colorLED((0, 0, 0)), (0, 0, 0))
        self.assertEqual(color.colorLED((10, 20, 40)), (63, 127, 255))
        self.assertEqual(color.colorLED("#FF0000"), (255, 0, 0))

    def test_rgb_to_hsl_grayscale_and_primary_hues(self):
        self.assertEqual(color.colorRGBtoHSL((0, 0, 0)), (0, 0, 0))
        self.assertEqual(color.colorRGBtoHSL((255, 255, 255)), (0, 0, 1))
        for rgb, expected_hue in [((255, 0, 0), 0), ((0, 255, 0), 1/3), ((0, 0, 255), 2/3), ((255, 0, 255), 5/6)]:
            self.assertAlmostEqual(color.colorRGBtoHSL(rgb)[0], expected_hue)

    def test_hsl_to_rgb_grayscale_and_colors(self):
        self.assertEqual(color.colorHSLtoRGB((0, 0, 1)), (255, 255, 255))
        self.assertEqual(color.colorHSLtoRGB((0, 0, 0.5)), (127, 127, 127))
        for a, e in zip(color.colorHSLtoRGB((0.25, 0.6, 0.75)), (191, 229, 153)):
            self.assertLessEqual(abs(a - e), 1)
        for hue, expected in enumerate(((255, 0, 0), (255, 255, 0),
                                        (0, 255, 0), (0, 255, 255),
                                        (0, 0, 255), (255, 0, 255))):
            with self.subTest(hue=hue):
                actual = color.colorHSLtoRGB((hue / 6, 1, 0.5))
                for a, e in zip(actual, expected):
                    self.assertLessEqual(abs(a - e), 1)

    def test_hsl_light_colors_and_round_trip(self):
        import colorsys
        for rgb in ((255, 128, 128), (200, 180, 220), (30, 90, 120),
                    (255, 255, 255), (0, 0, 0), (127, 127, 127),
                    (255, 0, 255), (255, 255, 0), (0, 255, 255)):
            with self.subTest(rgb=rgb):
                h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
                actual = color.colorRGBtoHSL(rgb)
                for a, e in zip(actual, (h, s, l)):
                    self.assertAlmostEqual(a, e)
                for a, e in zip(color.colorHSLtoRGB(actual), rgb):
                    self.assertLessEqual(abs(a - e), 1)

    def test_rgb_to_hsv_gray_and_hues(self):
        self.assertEqual(color.colorRGBtoHSV((0, 0, 0)), (0, 0, 0))
        self.assertEqual(color.colorRGBtoHSV((255, 255, 255)), (0, 0, 1))
        for rgb, hue in [((255, 0, 0), 0), ((0, 255, 0), 1/3), ((0, 0, 255), 2/3), ((255, 0, 255), 5/6)]:
            self.assertAlmostEqual(color.colorRGBtoHSV(rgb)[0], hue)
        self.assertAlmostEqual(color.colorRGBtoHSV((128, 64, 0))[1], 1)

    def test_hsv_to_rgb_all_sectors(self):
        for hue in (0, 1/6, 2/6, 3/6, 4/6, 5/6, 1):
            self.assertEqual(len(color.colorHSVtoRGB((hue, 1, 1))), 3)
        self.assertEqual(color.colorHSVtoRGB((0, 0, 1)), (255, 255, 255))
        self.assertEqual(color.colorHSVtoRGB((0, 0, 0)), (0, 0, 0))

    def test_palette_and_contrast(self):
        self.assertTrue(color.hsvPaletteColor((6, 13), (8, 17), 0.5, (0, 1), (0, 1)).startswith("#"))
        self.assertEqual(color.contrastColor("#FFFFFF"), "#000000")
        self.assertEqual(color.contrastColor((0, 0, 0)), "#FFFFFF")
        self.assertEqual(color.contrastColor("#000000"), "#FFFFFF")


class SyncerCoverageTests(unittest.TestCase):
    def test_default_simulation_paths(self):
        root = Path.home() / ".holiday-display-sync"
        self.assertEqual(Path(Vars.SIMULATE_LEFT), root / "left")
        self.assertEqual(Path(Vars.SIMULATE_RIGHT), root / "right")

    def test_roles_and_filename_fallback_and_override(self):
        with tempfile.TemporaryDirectory() as temp:
            source = os.path.join(temp, "holiday.hol")
            for is_left, suffix in ((True, Path(Vars.SIMULATE_LEFT).stem), (False, Path(Vars.SIMULATE_RIGHT).stem)):
                sync = sync_module.Syncer(is_left, simulate=True)
                self.assertEqual(sync.is_left(), is_left)
                self.assertEqual(sync.is_right(), not is_left)
                self.assertEqual(sync.filename(source), source)
                override = os.path.join(temp, "holiday." + suffix)
                Path(override).touch()
                self.assertEqual(sync.filename(source), override)
                Path(override).unlink()

    def test_sync_worker_selection_and_repeated_sync(self):
        for is_left in (True, False):
            for simulate in (True, False):
                sync = sync_module.Syncer(is_left, simulate=True)
                sync.simulate = simulate
                with patch.object(sync_module, "Thread") as thread_cls:
                    thread = thread_cls.return_value
                    sync.sync()
                    sync.sync()
                    self.assertEqual(thread_cls.call_count, 1)
                    self.assertTrue(thread.daemon)
                    thread.start.assert_called_once()
                    worker = thread_cls.call_args.kwargs["target"]
                    expected = ("_syncSimulate" if simulate else "_sync") + ("Left" if is_left else "Right")
                    self.assertEqual(worker.__name__, expected)
                    self.assertTrue(sync.syncing())
                    sync._Syncer__synced.set()
                    self.assertTrue(sync.synced())
                    thread.join.assert_called_once()
                    self.assertFalse(sync.syncing())

    def test_simulated_left_and_right_success(self):
        with tempfile.TemporaryDirectory() as temp:
            left = os.path.join(temp, "left")
            right = os.path.join(temp, "right")
            with patch.object(Vars, "SIMULATE_LEFT", left), patch.object(Vars, "SIMULATE_RIGHT", right):
                Path(right).mkdir()
                sync = sync_module.Syncer(True, simulate=True)
                completed = Event()
                sync._syncSimulateLeft(completed, Event())
                self.assertTrue(completed.is_set())
                self.assertFalse(Path(left).exists())
                Path(right).rmdir()
                with patch.object(sync_module.os.path, "isdir", side_effect=[True, False]):
                    completed = Event()
                    sync_module.Syncer(False, simulate=True)._syncSimulateRight(completed, Event())
                    self.assertTrue(completed.is_set())
                    self.assertFalse(Path(right).exists())

    def test_simulated_sync_stop_and_wait(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(Vars, "SIMULATE_LEFT", os.path.join(temp, "left")), patch.object(Vars, "SIMULATE_RIGHT", os.path.join(temp, "right")):
                for role in (True, False):
                    sync = sync_module.Syncer(role, simulate=True)
                    done = Event()
                    stop = Event(); stop.set()
                    (sync._syncSimulateLeft if role else sync._syncSimulateRight)(done, stop)
                    self.assertFalse(done.is_set())
                    with patch.object(stop, "wait", return_value=True):
                        (sync._syncSimulateLeft if role else sync._syncSimulateRight)(done, EventWithWait())
                left = Path(Vars.SIMULATE_LEFT)
                left.mkdir(exist_ok=True)
                sync = sync_module.Syncer(False, simulate=True)
                stop = Event(); stop.set()
                sync._syncSimulateRight(Event(), stop)

    def test_hardware_sync_paths_with_fake_gpio(self):
        for role in (True, False):
            sync = sync_module.Syncer(role, simulate=True)
            sync.simulate = False
            sync.outsync = Mock()
            sync.insync = Mock()
            sync.insync.is_pressed = True
            done = Event()
            if role:
                sync._syncLeft(done, Event())
            else:
                type(sync.insync).is_pressed = property(lambda self: next(self._states))
                sync.insync._states = iter([True, False])
                sync._syncRight(done, Event())
            self.assertTrue(done.is_set())
            sync.outsync.off.assert_called_once()
            sync.outsync.on.assert_called_once()

    def test_stop_and_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(Vars, "SIMULATE_LEFT", os.path.join(temp, "left")), patch.object(Vars, "SIMULATE_RIGHT", os.path.join(temp, "right")):
                for role in (True, False):
                    folder = Path(Vars.SIMULATE_LEFT if role else Vars.SIMULATE_RIGHT)
                    folder.mkdir()
                    sync = sync_module.Syncer(role, simulate=True)
                    sync.stop()
                    self.assertTrue(sync._Syncer__stop.is_set())
                    self.assertFalse(folder.exists())
                    sync.stop()  # missing folder is intentionally ignored


class EventWithWait(Event):
    def wait(self, timeout=None):
        return True
