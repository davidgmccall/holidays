import unittest
from unittest.mock import Mock
from display import Display


class CropEditorTests(unittest.TestCase):
    def test_opposing_crop_limits(self):
        obj = Display.__new__(Display)
        for name, value in dict(cropTop=3, cropBottom=4, cropLeft=5,
                                cropRight=6, cropWidth=20, cropHeight=10).items():
            setattr(obj, name, Mock(get=Mock(return_value=value)))
        obj._queryNumericProperty = Mock()
        for side, current, maximum in [('Top', 3, 5), ('Bottom', 4, 6),
                                       ('Left', 5, 13), ('Right', 6, 14)]:
            with self.subTest(side=side):
                getattr(obj, 'queryCrop' + side)()
                args, kwargs = obj._queryNumericProperty.call_args
                self.assertEqual(args, (getattr(obj, 'setCrop' + side), current))
                self.assertEqual((kwargs['from_'], kwargs['to']), (0, maximum))

    def test_invalid_saved_values_are_clamped_in_dialog_only(self):
        obj = Display.__new__(Display)
        obj.cropTop = Mock(get=Mock(return_value=100))
        obj.cropBottom = Mock(get=Mock(return_value=100))
        obj.cropHeight = Mock(get=Mock(return_value=10))
        obj._queryNumericProperty = Mock()
        obj.queryCropTop()
        args, kwargs = obj._queryNumericProperty.call_args
        self.assertEqual(args[1], 0)
        self.assertEqual(kwargs['to'], 0)
        obj.cropTop.set.assert_not_called()
        obj.cropBottom.set.assert_not_called()
