"""Synchronize editor controls without writing changes back to the element."""
from element import (ImageDisplayElement, TestDisplayElement, TextDisplayElement,
                     UntilDisplayElement, VideoDisplayElement)

_EDITOR_MENUS = ((VideoDisplayElement, 5), (ImageDisplayElement, 4),
                 (TextDisplayElement, 3), (UntilDisplayElement, 6),
                 (TestDisplayElement, None))

_FIELDS = (
    ('adjYText', 'setAdjYText'), ('adjHeightText', 'setAdjHeightText'),
    ('fontPath', 'setFontPath'), ('startIndex', 'setStartIndex'),
    ('repeat', 'setRepeatCnt'), ('stopIndex', 'setStopIndex'),
    ('maxIndex', 'setMaxIndex'), ('cropTop', 'setCropTop'),
    ('cropBottom', 'setCropBottom'), ('cropLeft', 'setCropLeft'),
    ('cropRight', 'setCropRight'), ('videoWidth', 'setCropWidth'),
    ('videoHeight', 'setCropHeight'), ('transIn', 'setTransIn'),
    ('transOut', 'setTransOut'),
)
_MISSING = object()


def sync_editor(controller, element, report):
    """Skip unsupported properties; isolate failures of individual controls."""
    for cls, enabled in _EDITOR_MENUS:
        if isinstance(element, cls):
            if cls is TextDisplayElement:
                controller.wordsPerLine.set(getattr(element, 'wordsPerLine', False))
            for index in (3, 4, 5, 6):
                controller.menu.entryconfigure(index, state='normal' if index == enabled else 'disabled')
            break

    def update(field, setter, label=None, default=_MISSING, predicate=None):
        try:
            value = getattr(element, field, default)
            if value is not _MISSING and (predicate is None or predicate(value)):
                getattr(controller, setter)(value, passToDisplayElement=False)
        except Exception:
            report(label or setter)

    update('data', 'setFontText', predicate=lambda value: isinstance(value, str))
    for field, setter in _FIELDS:
        update(field, setter, default=0 if field == 'adjHeightText' else _MISSING)
    try:
        value = getattr(element, 'antiAliasing', _MISSING)
        if value is not _MISSING:
            controller.fontAntiAliasing.set(value)
    except Exception:
        report('fontAntiAliasing')
    update('foregroundColor', 'setForegroundColor')
    update('backgroundColor', 'setBackgroundColor')
    update('topColor', 'setForegroundColor', 'setTopColor')
    update('bottomColor', 'setBackgroundColor', 'setBottomColor')
    if not controller.animate:
        try:
            controller.setDuration(element.getDuration(), passToDisplayElement=False)
        except Exception:
            report('setDuration')
