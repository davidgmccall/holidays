"""Playlist history operations, independent of Tkinter menus.

The controller supplies the playlist, history list, cursor and selection callback.
Structural edits retain a paired post-edit snapshot for navigation.
"""
import copy
from global_vars import Vars
from element.video_display import VideoDisplayElement


def snapshot(controller):
    index = controller.displayIndex
    return (index, Vars.UNDO_CHANGE, copy.deepcopy(controller.displayElements[index]))


def replace_current(controller):
    controller.undos[controller.undosIndex] = snapshot(controller)


def clear(controller):
    controller.undos = []
    controller.undosIndex = -1
    controller.appendUndo(snapshot(controller))


def append(controller, undo):
    if controller.undosIndex != len(controller.undos) - 1:
        del controller.undos[controller.undosIndex + 1 :]

    if undo[1] == Vars.UNDO_DELETE:
        # Retain saved properties, not the removed element’s runtime caches.
        undo = (undo[0], undo[1], copy.deepcopy(undo[2]))

    if undo[1] in (Vars.UNDO_MOVE, Vars.UNDO_DELETE):
        controller.undos.extend((undo, snapshot(controller)))
    elif undo[1] == Vars.UNDO_INSERT:
        controller.undos.extend((undo, (undo[0], Vars.UNDO_CHANGE, undo[2])))
    else:
        controller.undos.append(undo)

    while len(controller.undos) > Vars.UNDO_MAX_NUM:
        del controller.undos[0]
    # The oldest retained entry must be a restorable snapshot.
    while controller.undos and controller.undos[0][1] != Vars.UNDO_CHANGE:
        del controller.undos[0]
    controller.undosIndex = len(controller.undos) - 1


def undo(controller):
    if controller.undosIndex <= 0:
        return
    controller.undosIndex -= 1
    apply(controller, do_type="UNDO")


def _release_element(element):
    if isinstance(element, VideoDisplayElement):
        element.releaseVideo()


def apply(controller, do_type="UNDO"):
    (index, undoDo_Type, deOrIndex) = controller.undos[controller.undosIndex]
    if undoDo_Type == Vars.UNDO_CHANGE:
        restored = copy.deepcopy(deOrIndex)
        _release_element(controller.displayElements[index])
        controller.displayElements[index] = restored
        controller.setDisplayElement(index)
    elif undoDo_Type == Vars.UNDO_MOVE:
        (newIndex, oldIndex) = (index, deOrIndex)
        source, target = (oldIndex, newIndex) if do_type == "UNDO" else (newIndex, oldIndex)
        controller.displayElements.insert(target, controller.displayElements.pop(source))
        controller.setDisplayElement(target)
    elif undoDo_Type == Vars.UNDO_DELETE:
        if do_type == "UNDO":
            controller.displayElements.insert(index, copy.deepcopy(deOrIndex))
        else:
            _release_element(controller.displayElements[index])
            del controller.displayElements[index]
        controller.setDisplayElement(index)
    elif undoDo_Type == Vars.UNDO_INSERT:
        if do_type == "UNDO":
            _release_element(controller.displayElements[index])
            del controller.displayElements[index]
            controller.setDisplayElement(index - 1)
        else:
            controller.displayElements.insert(index, copy.deepcopy(deOrIndex))
            controller.setDisplayElement(index)
    if undoDo_Type in (Vars.UNDO_MOVE, Vars.UNDO_DELETE, Vars.UNDO_INSERT):
        controller.undosIndex += -1 if do_type == "UNDO" else 1


def redo(controller):
    if controller.undosIndex >= len(controller.undos) - 1:
        return
    controller.undosIndex += 1
    apply(controller, do_type="REDO")

