#!/usr/bin/env python3
"""Replace only the obsolete Pushover paragraph, preserving other README text."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
if not (root / 'holiday_display.py').is_file():
    raise SystemExit('Wrong repository')
path = root / 'README.md'
text = path.read_text(encoding='utf-8')
replacement = '''Pushover is optional and is not bundled with Holiday Display. Install the shared [Pushover distribution](https://github.com/davidgmccall/pushover) using the same Python interpreter as the display (requires the packaging-enabled checkout):

```bash
python3 -m pip install -e ~/bin/all/pushover
export PUSHOVER_CONFIG_FILE="$HOME/bin/all/pushover/pushover_secrets.py"
```

Set `PUSHOVER_APP_TOKEN` privately in the launch environment to the configured Holiday Display application token or alias. The example configuration path can be changed to the location of your trusted private file. Keep credentials outside Git. Standard installation removes the need for a custom `PYTHONPATH` or legacy `local-pushover.pth` file.

Without an application token, notifications are skipped; missing modules and notification failures do not interrupt display maintenance. The enable flag represents user preference, not backend availability. Use `--no-pushover` to disable notifications explicitly even when the module is installed.'''
if replacement in text:
    print('PASS: README already updated')
else:
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith('The custom `pushover.py` module is not bundled and is not required.') and 'PUSHOVER_APP_TOKEN' in line]
    if len(matches) != 1:
        raise SystemExit('README unchanged: expected exactly one legacy Pushover paragraph; inspect manually')
    lines[matches[0]] = replacement + '\n'
    path.write_text(''.join(lines), encoding='utf-8')
    print('PASS: Updated Pushover installation instructions')
