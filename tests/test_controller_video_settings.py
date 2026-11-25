"""Headless regression tests for controller video settings and frame conversion."""
import os
import sys
import types
import unittest
from unittest.mock import Mock, patch

if 'pushover' not in sys.modules:
    try:
        import pushover  # noqa: F401
    except ImportError:
        sys.modules['pushover'] = types.ModuleType('pushover')
os.environ.setdefault('PUSHOVER_APP_TOKEN', '')

from display import Display


class ControllerVideoSettingsTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.callDisplayElementFunc = Mock()
        c.videoMenu = Mock()
        for key in ('repeatCnt', 'startIndex', 'stopIndex', 'maxIndex',
                    'cropTop', 'cropBottom', 'cropLeft', 'cropRight',
                    'cropWidth', 'cropHeight'):
            field = Mock()
            field.get.return_value = 0
            setattr(c, key, field)
        return c

    def test_video_settings_propagate_and_update_menu(self):
        c = self.controller()
        cases = [('RepeatCnt', 3, 1), ('StartIndex', 4, 2),
                 ('StopIndex', 8, 3), ('CropTop', 2, 4),
                 ('CropBottom', 5, 5), ('CropLeft', 6, 6),
                 ('CropRight', 7, 7)]
        for suffix, value, menu_index in cases:
            with self.subTest(setting=suffix):
                c.callDisplayElementFunc.reset_mock()
                c.videoMenu.reset_mock()
                getattr(c, 'set' + suffix)(value)
                getattr(c, suffix[0].lower() + suffix[1:]).set.assert_called_with(value)
                c.callDisplayElementFunc.assert_called_once_with('set' + suffix, value)
                self.assertEqual(c.videoMenu.entryconfigure.call_args.args[0], menu_index)

    def test_video_settings_do_not_propagate_when_disabled(self):
        c = self.controller()
        for suffix in ('RepeatCnt', 'StartIndex', 'StopIndex', 'MaxIndex',
                       'CropTop', 'CropBottom', 'CropLeft', 'CropRight',
                       'CropWidth', 'CropHeight'):
            with self.subTest(setting=suffix):
                c.callDisplayElementFunc.reset_mock()
                getattr(c, 'set' + suffix)(9, passToDisplayElement=False)
                c.callDisplayElementFunc.assert_not_called()

    def test_video_settings_ignore_none(self):
        c = self.controller()
        for suffix in ('RepeatCnt', 'StartIndex', 'StopIndex', 'MaxIndex',
                       'CropTop', 'CropBottom', 'CropLeft', 'CropRight',
                       'CropWidth', 'CropHeight'):
            with self.subTest(setting=suffix):
                getattr(c, 'set' + suffix)(None)
                getattr(c, suffix[0].lower() + suffix[1:]).set.assert_not_called()
        c.callDisplayElementFunc.assert_not_called()
        c.videoMenu.entryconfigure.assert_not_called()

    def test_video_dialog_bounds_and_cancellation(self):
        c = self.controller()
        c.root = Mock()
        for field, value in [('startIndex', 2), ('stopIndex', 8),
                             ('maxIndex', 20), ('cropHeight', 60), ('cropWidth', 80)]:
            getattr(c, field).get.return_value = value
        cases = [('RepeatCnt', 1, 10), ('StartIndex', 0, 8),
                 ('StopIndex', 2, 20), ('CropTop', 0, 59),
                 ('CropBottom', 0, 59), ('CropLeft', 0, 79), ('CropRight', 0, 79)]
        for suffix, low, high in cases:
            with self.subTest(setting=suffix), patch('display.NumberDialog') as dialog:
                setter = Mock()
                setattr(c, 'set' + suffix, setter)
                query = getattr(c, 'query' + suffix)
                dialog.return_value.value = None
                query()
                setter.assert_not_called()
                self.assertEqual(dialog.call_args.kwargs['from_'], low)
                self.assertEqual(dialog.call_args.kwargs['to'], high)
                dialog.return_value.value = low
                query()
                setter.assert_called_once_with(low)

    def test_video_settings_without_menu(self):
        c = self.controller()
        c.videoMenu = None
        c.setCropTop(0)
        c.cropTop.set.assert_called_once_with(0)
        c.callDisplayElementFunc.assert_called_once_with('setCropTop', 0)

    def test_video_getters_read_current_values(self):
        c = self.controller()
        for suffix in ('RepeatCnt', 'StartIndex', 'StopIndex', 'CropTop',
                       'CropBottom', 'CropLeft', 'CropRight', 'CropWidth', 'CropHeight'):
            with self.subTest(setting=suffix):
                field = getattr(c, suffix[0].lower() + suffix[1:])
                field.get.return_value = 17
                self.assertEqual(getattr(c, 'get' + suffix)(), 17)

    def test_convert_video_to_images_preserves_order_and_visual_settings(self):
        from element.video_display import VideoDisplayElement
        c = self.controller()
        c.displayIndex = 0
        video = Mock(spec=VideoDisplayElement)
        video.duration = 1234
        video.topColor = (1, 2, 3)
        video.bottomColor = (4, 5, 6)
        video.convertVideoToImages.return_value = [('frame-a', None), ('frame-b', (0, 0, 1, 1))]
        c.displayElements = [video, 'after']
        c.setDisplayElement = Mock()
        with patch('display.ImageDisplayElement', side_effect=lambda **kwargs: kwargs) as constructor:
            c.convertVideoToImages()
        self.assertEqual(constructor.call_count, 2)
        self.assertEqual([x['data'] for x in c.displayElements[1:3]], ['frame-a', 'frame-b'])
        self.assertEqual(c.displayElements[3], 'after')
        self.assertEqual(c.displayElements[1]['duration'], 1234)
        self.assertEqual(c.displayElements[1]['foregroundColor'], (1, 2, 3))
        self.assertEqual(c.displayElements[1]['backgroundColor'], (4, 5, 6))
        c.setDisplayElement.assert_called_once_with(0)

    def test_convert_non_video_is_noop(self):
        c = self.controller()
        c.displayIndex = 0
        c.displayElements = [Mock()]
        c.setDisplayElement = Mock()
        with patch('display.ImageDisplayElement') as constructor:
            c.convertVideoToImages()
        constructor.assert_not_called()
        c.setDisplayElement.assert_not_called()


if __name__ == '__main__':
    unittest.main()
