"""Playlist completion contract shared by the display controller and tests."""


def should_advance_playlist(element, frame):
    """Advance only when an element signals completion by returning None.

    ImageDisplayElement and UntilDisplayElement expose isPlaybackComplete,
    but other element types have their own completion lifecycles.  Keep
    the historical display() return-value contract for all element types.
    """
    return frame is None
