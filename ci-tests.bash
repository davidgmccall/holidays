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

printf '\n\033[7m Headless regression and branch coverage \033[0m\n'
"$PYTHON" -m coverage erase
xvfb-run -a "$PYTHON" -m coverage run --branch -m unittest discover -s tests -v

printf '\n\033[7m Coverage reports \033[0m\n'
"$PYTHON" -m coverage html
"$PYTHON" -m coverage xml
"$PYTHON" -m coverage report --show-missing --fail-under=100
