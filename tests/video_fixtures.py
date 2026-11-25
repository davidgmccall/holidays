"""Fresh video runtime state for decoder-independent tests."""
from element.video_display import VideoDisplayElement


def runtime_video():
    element = VideoDisplayElement.__new__(VideoDisplayElement)
    element._initializeRuntimeState()
    return element
