# Holiday Display

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

<!-- phase-15b.2-verification:start -->
![Application version](https://img.shields.io/badge/application%20version-1.0.6-blue)
![Recorded Python tests](https://img.shields.io/badge/recorded%20Python%20tests-882%20passing-brightgreen)
![Recorded Python coverage](https://img.shields.io/badge/recorded%20Python%20coverage-100%25-brightgreen)

Latest recorded local verification (2026-11-30, Python 3.14.4): **882 Python tests passed (no skips)**, 5,788 executable statements and 1,764 branches, all covered (100%). These are recorded results, not live CI status. See the [changelog](documentation/CHANGELOG.md).
<!-- phase-15b.2-verification:end -->

<!-- phase-15b.3-release:start -->
**Release candidate:** `1.0.6`. See the [changelog](documentation/CHANGELOG.md).
<!-- phase-15b.3-release:end -->

Holiday Display is a Python desktop application for creating, editing and playing animated holiday and seasonal displays. Build reusable playlists of images, videos, animated text and holiday countdowns, then play them in a window or on a dedicated portrait-oriented display.

Designed for Linux desktops and Raspberry Pi installations, the application supports calendar-driven playlist selection and optional synchronization between two displays.

## Features

- Interactive playlist editor with previews, reordering, copy/paste, undo and redo.
- Image and video playback, configurable durations, scaling and transitions.
- Scrolling text and animated letter-drop text, with configurable fonts and colors.
- Holiday countdowns with animated text effects, singular/plural day labels and holiday-day messages.
- Fade, scroll, zoom, random reveal, spiral and seasonal particle transitions, including snow and autumn leaves.
- Calendar-based playlist selection, including recurring holidays and year-specific dates.
- Optional automatic animation based on sunrise and sunset.
- Optional GPIO synchronization for paired left/right displays, with simulation support.
- Optional Pushover notifications; the application runs without the custom Pushover module.
- Self-contained JSON-based `.hol` playlists with embedded media, atomic saving and legacy playlist import.

## Getting started

### Prerequisites

- Python 3.13 or 3.14 (regression-tested development versions).
- Linux with a graphical desktop session and Tkinter support.
- pip and a virtual environment.

On Debian or Ubuntu, install the system packages as appropriate for your Python installation:

```bash
sudo apt install python3-venv python3-tk xvfb xauth
```

Tkinter must be available for the particular Python interpreter you use. `xvfb` and `xauth` are needed for headless GUI tests, not ordinary desktop playback.

### Installation

Clone or download this repository, enter its root directory, and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Runtime dependencies include Pillow, OpenCV, python-dateutil, Pydantic 2, Requests, PySide6, Astral and Source Monitor. Tkinter is supplied by Python or the operating system. GPIO and Pushover are optional.

### Launch the editor

```bash
python holiday_display.py --no-pushover noauto
```

Open an existing `.hol` playlist or add images, videos, text and countdown elements using the editor. Save the resulting playlist through the File menu.

### Play a playlist

```bash
python holiday_display.py christmas.hol animate noauto --no-pushover
```

Replace `christmas.hol` with an existing playlist path. You can also pass image or video files directly:

```bash
python holiday_display.py photo.jpg clip.mp4 noauto --no-pushover
```

### Dedicated portrait display

```bash
python holiday_display.py christmas.hol fullscreen animate noauto --no-pushover
```

Fullscreen mode requires a portrait-oriented screen. Configure the screen orientation through your operating system first.

## Demo playlists

The `config/` directory contains two self-contained demonstration playlists for exploring the available display elements and transitions, and for performing visual regression checks after animation changes. Images and video are embedded in the `.hol` files; no separate media downloads are required.

| Demo file | Elements | Description |
| --- | ---: | --- |
| [`all_transitions_demo.hol`](config/all_transitions_demo.hol) | 25 | All 20 incoming and 20 outgoing transition options (including no transition), plus all five display element types. |
| [`all_transitions_with_next_demo.hol`](config/all_transitions_with_next_demo.hol) | 51 | All original demonstrations plus 13 With Next transition pairs. |

Both playlists include images, scrolling text, animated letter-drop text, a Christmas countdown, an embedded video and a display test pattern.

### Run the demos

From the repository root, with the Python environment activated:

```bash
python holiday_display.py config/all_transitions_demo.hol animate noauto --no-pushover
python holiday_display.py config/all_transitions_with_next_demo.hol animate noauto --no-pushover
```

Run either command individually. Add `fullscreen` for playback on a dedicated portrait display. Use `noanimate` instead of `animate` to inspect the playlist manually in the editor.

### With Next transitions

The expanded demo uses contrasting blue source and orange destination images to demonstrate Fade, Zoom, all eight scroll directions, Random, Spiral In and Spiral Out. Each source uses an outgoing transition with **With Next** enabled (`useOther=True`), and its destination has no incoming transition. This demonstrates transitioning directly into the next image rather than a blank background.

Seasonal particle effects (snow, autumn leaves, hearts, shamrocks, flower petals and Christmas ornaments) are demonstrated in standard mode because their current rendering implementations do not use the next image.

These playlists are intended for manual visual testing of transition direction, image continuity, animation timing and display element playback. They complement, rather than replace, the automated unit tests.

## Command-line options

The application accepts the following options (many also support abbreviated forms):

| Option | Description |
| --- | --- |
| `help` | Print command-line help (requires a graphical session). |
| `animate` / `noanimate` | Enable or disable automatic playback. |
| `auto` / `noauto` | Enable or disable sunrise/sunset animation control. |
| `fullscreen` / `nofullscreen` | Request or disable fullscreen playback. |
| `display=560,1000` | Set display width and height in pixels. |
| `preferred=900,1600` | Set preferred media dimensions. |
| `screen=1920,1080` | Set screen dimensions used by the application. |
| `+0+0` | Set window position. |
| `seasons=path/to/seasons.json` | Select playlists automatically using a seasonal calendar. |
| `left` / `right` | Select a synchronized display role. |
| `simulate` | Use simulated synchronization instead of GPIO. |
| `inpin=NUMBER` / `outpin=NUMBER` | Configure synchronization GPIO pins. |
| `--no-pushover` | Disable Pushover notifications. |
| `--no-auto-restart` | Disable source-triggered automatic restart. |
| `debug` / `trace` | Enable diagnostic output. |

The parser also accepts `grid=w,h`; the current startup code computes the effective grid size from the display dimensions, so the supplied value is not necessarily the actual grid size.

### Keyboard shortcuts

| Key | Action |
| --- | --- |
| `Space` or `F` | Step animation forward |
| `B` or `Backspace` | Step animation backward |
| `S` | Toggle animation |
| `E` | Toggle edit mode |
| `Ctrl+O` | Open playlist |
| `Ctrl+S` | Save playlist |
| `Ctrl+Z` / `Ctrl+R` | Undo / redo |
| `Ctrl+C` / `Ctrl+X` / `Ctrl+V` | Copy / cut / paste |
| `Up` / `Down` | Previous / next element |
| `Home` / `End` | First / last element |
| `Esc` or `Ctrl+Q` | Quit |

## Seasonal playlists

Create a `seasons.json` file alongside your `.hol` playlists. For example:

```json
{
  "default.hol": {"dates": "default"},
  "christmas.hol": {"dates": "12/25", "days": -24}
}
```

This example selects the Christmas playlist from December 1 through December 25, inclusive, and the default playlist on other days. Both referenced files must exist. Relative paths are resolved relative to the calendar file.

```bash
python holiday_display.py seasons=seasons.json animate noauto --no-pushover
```

The calendar also supports weekday-based holidays, explicit year-specific dates, date ranges, increments and actual holiday dates for countdowns. Chinese New Year playlists can use year-specific artwork named `chinese_new_year_YYYY_ai.hol`, with `chinese_new_year.hol` as the generic fallback.

Seasonal mode includes scheduled playlist reloads. Review `seasonal_scheduler.py` before deploying unattended, particularly its conditional system reboot behavior.

## Automatic source restart

Source Monitor v1.0.0 is installed from the checksum-pinned wheel in `requirements.txt`. Automatic restart is enabled by default, including during paused playback. The monitored sources include the application modules and the active seasonal calendar, when configured.

The application polls selected runtime sources every five seconds, independently of playback, and waits for ten seconds without newly observed changes before restarting. Editable local installations of Pushover and Source Monitor are included when identified through their installation metadata; ordinary wheel installations are not monitored. Tests, caches, private Pushover credentials and unrelated directories are excluded. A failed scan or invalid changed file defers restart until the batch passes preflight. Monitoring is metadata-based and validation does not guarantee successful imports or startup. Use `--no-auto-restart` to disable automatic source-triggered restarts; this does not disable normal scheduled or manual operations.

The current process performs normal display cleanup before replacement, preserving its Python interpreter, command-line arguments and working directory. Changed Python is syntax-checked and changed calendar JSON must be readable and have an object at its root. Save playlist edits first or launch with `--no-auto-restart` while editing; unsaved changes are not automatically saved.

## Optional integrations

### Sunrise and sunset

Weather integration uses the OpenWeather One Call API. Set your own API key and location before enabling automatic sunrise/sunset control:

```bash
export OPENWEATHER_API_KEY='YOUR_API_KEY'
export WEATHER_LATITUDE='YOUR_LATITUDE'
export WEATHER_LONGITUDE='YOUR_LONGITUDE'
python holiday_display.py christmas.hol animate auto --no-pushover
```

Use decimal coordinates and an API key authorized for the endpoint. Failed weather requests retain the previous sun times and are retried. Use `noauto` if you do not want automatic animation control.

### Raspberry Pi synchronization

Install GPIO support separately when needed:

```bash
python -m pip install gpiozero
```

The `left` and `right` roles support paired displays. Configure the pins for your wiring; input and output pins must differ. Use `simulate` for development without GPIO hardware. GPIO availability alone does not guarantee that a particular pin configuration will work.

### Pushover

Pushover is optional and is not bundled with Holiday Display. Version 1.1.0 of the [Pushover distribution](https://github.com/davidgmccall/pushover) supports standard installation. Install a verified wheel from the project releases with the same Python interpreter as the display, or use a reviewed editable checkout:

```bash
python3 -m pip install /path/to/dgm_pushover-1.1.0-py3-none-any.whl
# Alternative for development (use instead of the wheel):
# python3 -m pip install -e /path/to/pushover
export PUSHOVER_CONFIG_FILE="/absolute/private/path/pushover_secrets.py"
```

Set `PUSHOVER_APP_TOKEN` privately in the launch environment to the configured Holiday Display application token or alias. The example configuration path can be changed to the location of your trusted private file. Keep credentials outside Git. Standard installation removes the need for a custom `PYTHONPATH` or legacy `local-pushover.pth` file.

Without an application token, notifications are skipped; missing modules and notification failures do not interrupt display maintenance. The enable flag represents user preference, not backend availability. Use `--no-pushover` to disable notifications explicitly even when the module is installed.

## Testing and coverage

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run the complete test suite under a virtual display:

```bash
xvfb-run -a python -m unittest discover -s tests -v
```

Generate statement and branch coverage reports:

```bash
python -m coverage erase
xvfb-run -a python -m coverage run --branch -m unittest discover -s tests
python -m coverage report -m
python -m coverage html
```

Open `htmlcov/index.html` to view the detailed report. The repository's `.coveragerc` excludes tests and external packages from production coverage.

## Project structure

```text
holiday_display.py       Application entry point and version
display.py              GUI, playlist editing and playback
element/                Image, video, text and countdown elements
transition/             Animation and transition implementations
dialog/                 GUI dialogs
global_vars/            Shared application configuration
load_hol_json/          JSON playlist loading
syncer/                 GPIO and simulated synchronization
seasons.py              Holiday calendar and playlist selection
seasonal_scheduler.py   Scheduled maintenance and animation policy
source_watch/           Source monitoring and restart coordination
weather.py              Asynchronous weather requests
playlist_json.py        Atomic playlist persistence
undo_history.py         Undo and redo management
config/                 Demo playlists and seasonal configuration
tests/                  Automated regression tests
requirements.txt        Runtime dependencies
requirements-dev.txt    Development dependencies
.coveragerc             Coverage configuration
```

The included `holiday_edit.bash`, `holiday_fullscreen.bash` and `holiday_test.bash` scripts are deployment-specific examples. They rely on local paths and an external `wrap_script.bash`; the direct Python commands above do not require those wrappers.

## Versioning

The current application version is **1.0.6**; Git release tags are maintained separately. The application prints its version at startup, and the version constant is maintained in `holiday_display.py`. Releases follow semantic versioning: patch releases for fixes, minor releases for compatible features, and major releases for incompatible changes.

## Contributing

Bug reports, feature suggestions and merge/pull requests are welcome. Include reproduction steps, Python and operating system versions, and relevant logs with secrets removed. Run the full test suite and add regression tests for behavior changes. Preserve playlist compatibility unless a migration is explicitly documented.

## Security and deployment

Before publishing or deploying, remove hardcoded API credentials from source files and launcher scripts, rotate exposed credentials, and use environment variables or an appropriate secret store. Do not commit private configuration, credentials or media that you do not have permission to distribute. Review scheduled reboot behavior and GPIO wiring before unattended operation.

## License

Copyright (c) 2026 David McCall.

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

Third-party dependencies and media remain subject to their respective licenses.
