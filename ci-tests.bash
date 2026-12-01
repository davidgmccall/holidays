#!/usr/bin/env bash
# Shared headless regression runner for local and hosted CI.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export GIT_PAGER=cat PAGER=cat
export QT_QPA_PLATFORM=xcb
PYTHON="${PYTHON:-python3}"

printf '\n\033[7m Python and GUI dependencies \033[0m\n'
"$PYTHON" --version
"$PYTHON" -c 'import tkinter, PySide6, cv2, PIL, coverage, astral, numpy'

# Require the independently released package, not a copy in the application tree.
"$PYTHON" -I - <<'PYTHON_CHECK'
from importlib.metadata import requires, version
from pathlib import Path
import source_monitor
from source_monitor import SourceMonitor

if version("dgm-source-monitor") != "1.0.0" or requires("dgm-source-monitor"):
    raise SystemExit("Unexpected source-monitor package metadata")
if (Path("source_monitor").exists() or Path("source_monitor.py").exists()
        or Path(source_monitor.__file__).resolve().is_relative_to(Path.cwd().resolve() / "source_monitor")):
    raise SystemExit("Source monitor must not be vendored in the application")
print("Source Monitor 1.0.0: installed, no runtime dependencies")
PYTHON_CHECK

printf '\n\033[7m Headless regression and branch coverage \033[0m\n'
"$PYTHON" -m coverage erase
xvfb-run -a "$PYTHON" -m coverage run --branch -m unittest discover -s tests -v

printf '\n\033[7m Coverage reports \033[0m\n'
"$PYTHON" -m coverage html
"$PYTHON" -m coverage xml
"$PYTHON" -m coverage report --show-missing --fail-under=100
