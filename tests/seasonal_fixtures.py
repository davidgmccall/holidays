"""Temporary on-disk season configuration helpers."""
import json


def write_season_config(root, definitions):
    """Create playlist placeholders and write a season configuration."""
    for name in definitions:
        if not name.startswith('#'):
            (root / name).touch()
    config = root / 'seasons.json'
    config.write_text(json.dumps(definitions))
    return config
