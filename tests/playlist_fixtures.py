"""Shared helpers for playlist serialization tests."""
import io
from playlist_json import write_playlist_json


def serialize(*elements):
    output = io.BytesIO()
    write_playlist_json(output, elements)
    return output.getvalue()
