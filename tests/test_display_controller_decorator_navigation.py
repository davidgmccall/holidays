"""Headless tests for controller navigation and mutation guards."""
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

from display import Display, editable, noEditMode, pause, undoable, updateUndoMenu
from global_vars import Vars


class ControllerDecoratorNavigationTests(unittest.TestCase):
    def controller(self):
        c = Display.__new__(Display)
        c.displayElements = [Mock(), Mock(), Mock()]
        c.displayIndex = 1
        c.animate = False
        c.editMode = False
        c.inSaveUndo = False
        c.cancelUndo = False
        c.undos = []
        c.undosIndex = 0
        c.undoParentMenu = None
        c.paint = Mock()
        c.setAnimation = Mock(side_effect=lambda value: setattr(c, 'animate', value))
        c.setDisplayElement = Mock(side_effect=lambda index: setattr(c, 'displayIndex', index))
        c.appendUndo = Mock()
        c.grabForegroundFromGrid = False
        c.grabBackgroundFromGrid = False
        c.grabForegroundFromPalette = False
        c.grabBackgroundFromPalette = False
        return c

    def test_navigation_boundaries_delegated_to_selection(self):
        c = self.controller()
        c.prior(); c.next(); c.home(); c.end()
        self.assertEqual([x.args[0] for x in c.setDisplayElement.call_args_list], [0, 1, 0, 2])

    def test_pause_restores_animation_and_returns_result(self):
        c = self.controller()
        c.animate = True
        @pause
        def operation(controller):
            self.assertFalse(controller.animate)
            return 'done'
        self.assertEqual(operation(c), 'done')
        self.assertTrue(c.animate)
        self.assertEqual([x.args[0] for x in c.setAnimation.call_args_list], [False, True])

    def test_editable_requires_edit_mode_or_color_picker(self):
        c = self.controller()
        action = Mock()
        guarded = editable(lambda controller: action())
        guarded(c)
        c.editMode = True; guarded(c)
        c.animate = True; guarded(c)
        c.grabForegroundFromPalette = True; guarded(c)
        self.assertEqual(action.call_count, 2)

    def test_no_edit_mode_restores_state_without_repaint_when_disabled(self):
        c = self.controller()
        c.editMode = False
        seen = []
        noEditMode(lambda controller: seen.append(controller.editMode))(c)
        self.assertEqual(seen, [False])
        c.paint.assert_not_called()

    def test_no_edit_mode_repaints_when_element_has_no_frame(self):
        c = self.controller()
        c.editMode = True
        c.displayElements[1].display.return_value = None
        noEditMode(lambda controller: self.assertFalse(controller.editMode))(c)
        self.assertTrue(c.editMode)
        c.displayElements[1].stepAnimationForward.assert_called_once_with()
        self.assertEqual(c.paint.call_count, 2)

    def test_no_edit_mode_repaints_once_for_existing_frame(self):
        c = self.controller()
        c.editMode = True
        c.displayElements[1].display.return_value = object()
        noEditMode(lambda controller: None)(c)
        c.displayElements[1].stepAnimationForward.assert_not_called()
        c.paint.assert_called_once_with()

    def test_undoable_change_records_snapshot(self):
        c = self.controller()
        @undoable
        def change(controller):
            controller.displayIndex = 2
        change(c)
        self.assertEqual(c.appendUndo.call_args.args[0][0:2], (2, Vars.UNDO_CHANGE))
        self.assertFalse(c.inSaveUndo)

    def test_undoable_cancel_skips_history_and_resets_flag(self):
        c = self.controller()
        @undoable
        def change(controller):
            controller.cancelUndo = True
        change(c)
        c.appendUndo.assert_not_called()
        self.assertFalse(c.cancelUndo)

    def test_undoable_nested_skips_duplicate_history(self):
        c = self.controller()
        @undoable
        def change(controller):
            controller.displayIndex = 2
        @undoable
        def outer(controller):
            change(controller)
        outer(c)
        c.appendUndo.assert_called_once()

    def test_update_undo_menu_sets_undo_redo_states(self):
        c = self.controller()
        c.undoParentMenu = Mock()
        c.undosIndex = 1
        c.undos = ['a', 'b', 'c']
        updateUndoMenu(lambda controller: None)(c)
        self.assertEqual(c.undoParentMenu.entryconfigure.call_args_list[0].args, (1,))
        self.assertEqual(c.undoParentMenu.entryconfigure.call_args_list[0].kwargs, {'state': 'normal'})
        self.assertEqual(c.undoParentMenu.entryconfigure.call_args_list[1].kwargs, {'state': 'normal'})

    def test_update_undo_menu_disables_boundary_actions(self):
        c = self.controller()
        c.undoParentMenu = Mock()
        c.undosIndex = 0
        c.undos = ['a']
        updateUndoMenu(lambda controller: None)(c)
        self.assertEqual([x.kwargs['state'] for x in c.undoParentMenu.entryconfigure.call_args_list], ['disabled', 'disabled'])

    def test_update_undo_menu_catches_callback_failure(self):
        c = self.controller()
        with patch('display.print_exception') as report:
            updateUndoMenu(lambda controller: 1 / 0)(c)
        report.assert_called_once_with()

    def test_pause_restores_state_on_failure(self):
        for initial in (True, False):
            with self.subTest(initial=initial):
                c = self.controller()
                c.animate = initial
                @pause
                def operation(controller):
                    self.assertFalse(controller.animate)
                    raise RuntimeError('operation failed')
                with self.assertRaisesRegex(RuntimeError, 'operation failed'):
                    operation(c)
                self.assertEqual(c.animate, initial)

    def test_undoable_failure_allows_next_operation(self):
        c = self.controller()
        @undoable
        def change(controller):
            controller.cancelUndo = True
            raise RuntimeError('operation failed')
        with self.assertRaisesRegex(RuntimeError, 'operation failed'):
            change(c)
        self.assertFalse(c.inSaveUndo)
        self.assertFalse(c.cancelUndo)
        c.appendUndo.assert_not_called()
        undoable(lambda controller: None)(c)
        c.appendUndo.assert_called_once()

    def test_undoable_failed_delete_preparation_restores_flags(self):
        c = self.controller()
        c.displayIndex = 99
        @undoable
        def deleteElement(controller):
            self.fail('invalid selection must fail before callback')
        with self.assertRaises(IndexError):
            deleteElement(c)
        self.assertFalse(c.inSaveUndo)
        self.assertFalse(c.cancelUndo)

    def test_no_edit_mode_restores_state_on_callback_or_render_failure(self):
        for initial in (True, False):
            c = self.controller()
            c.editMode = initial
            @noEditMode
            def operation(controller):
                self.assertFalse(controller.editMode)
                raise RuntimeError('callback failed')
            with self.assertRaisesRegex(RuntimeError, 'callback failed'):
                operation(c)
            self.assertEqual(c.editMode, initial)
            c.paint.assert_not_called()
        c = self.controller()
        c.editMode = True
        c.displayElements[1].display.side_effect = RuntimeError('render failed')
        with self.assertRaisesRegex(RuntimeError, 'render failed'):
            noEditMode(lambda controller: None)(c)
        self.assertTrue(c.editMode)

    def test_decorator_metadata_and_stacked_undo_classification(self):
        c = self.controller()
        @undoable
        @pause
        def move(controller):
            """Move selection."""
            controller.displayIndex = 2
        self.assertEqual(move.__name__, 'move')
        self.assertEqual(move.__doc__, 'Move selection.')
        move(c)
        c.appendUndo.assert_called_once_with((1, Vars.UNDO_MOVE, 2))
