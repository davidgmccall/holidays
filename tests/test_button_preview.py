import unittest
from unittest.mock import Mock, patch

from element.display import DisplayElement


class ButtonPreviewTests(unittest.TestCase):
    def test_preview_keeps_image_reference(self):
        element = object.__new__(DisplayElement)
        element.button = Mock()
        preview = object()
        photo = object()
        with patch("PIL.ImageTk.PhotoImage", return_value=photo) as factory:
            element._setButtonPreview(preview)
        factory.assert_called_once_with(preview)
        self.assertIs(element.buttonImage, photo)
        element.button.config.assert_called_once_with(image=photo)

    def test_preview_replaces_previous_image(self):
        element = object.__new__(DisplayElement)
        element.button = Mock()
        first, second = object(), object()
        with patch("PIL.ImageTk.PhotoImage", side_effect=[first, second]):
            element._setButtonPreview(object())
            self.assertIs(element.buttonImage, first)
            element._setButtonPreview(object())
        self.assertIs(element.buttonImage, second)
        self.assertEqual(element.button.config.call_count, 2)

    def test_four_elements_use_shared_preview(self):
        from element.image_display import ImageDisplayElement
        from element.text_display import TextDisplayElement
        from element.test_display import TestDisplayElement
        from element.until_display import UntilDisplayElement
        for cls in (ImageDisplayElement, TextDisplayElement,
                    TestDisplayElement, UntilDisplayElement):
            with self.subTest(element=cls.__name__):
                self.assertIs(cls._setButtonPreview, DisplayElement._setButtonPreview)
