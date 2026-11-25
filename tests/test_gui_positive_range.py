import unittest
from unittest.mock import Mock, patch


class GuiStepRangeTests(unittest.TestCase):
    def test_both_step_dialogs_offer_only_positive_counts(self):
        from display import Display
        for direction in ("In", "Out"):
            with self.subTest(direction=direction):
                c = Display.__new__(Display)
                c.root = object()
                c.animate = False
                c.setAnimation = Mock()
                c.numPixelsX, c.numPixelsY = 16, 20
                setattr(c, "trans" + direction + "Steps", 5)
                setter = Mock()
                setattr(c, "setTrans" + direction + "Steps", setter)
                with patch("display.NumberDialog") as dialog:
                    dialog.return_value.value = 1
                    getattr(c, "queryTrans" + direction + "Steps")()
                    dialog.assert_called_once_with(c.root, 5, label="Steps:", from_=1, to=320)
                setter.assert_called_once_with(1)
