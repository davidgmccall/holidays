"""Shared menu registration preserves lazy options and callbacks."""
import unittest
from unittest.mock import Mock
from display import Display
from global_vars import Vars


class MenuRegistrationTests(unittest.TestCase):
    def test_options_are_only_evaluated_once(self):
        controller = Display.__new__(Display)
        controller.openParentMenu = None
        first, second = Mock(), Mock()
        callback = Mock()
        options = Mock(return_value={'label': 'Open', 'command': callback})
        controller._registerMenuCommand(first, 'openParentMenu', options)
        controller._registerMenuCommand(second, 'openParentMenu', options)
        options.assert_called_once_with()
        first.add_command.assert_called_once_with(label='Open', command=callback)
        second.add_command.assert_not_called()
        self.assertIs(controller.openParentMenu, first)

    def test_open_and_merge_callbacks_preserve_arguments(self):
        controller = Display.__new__(Display)
        controller.openParentMenu = controller.mergeParentMenu = None
        controller.open = Mock()
        for register, mode, label, accelerator in (
            (controller.addOpenMenu, Vars.REPLACE, 'Open', 'CTRL-O'),
            (controller.addMergeMenu, Vars.MERGE, 'Merge', 'CTRL-M'),
        ):
            menu = Mock()
            register(menu)
            options = menu.add_command.call_args.kwargs
            self.assertEqual(options['label'], label)
            self.assertEqual(options['accelerator'], accelerator)
            options['command']()
            controller.open.assert_called_with(replaceOrMerge=mode)
