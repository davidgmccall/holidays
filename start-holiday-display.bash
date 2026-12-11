#!/usr/bin/env bash
# Portable foreground launcher; local deployment wrappers are separate.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
PYTHON=${PYTHON:-python3}
if ! command -v -- "$PYTHON" >/dev/null 2>&1; then
    printf 'Python interpreter not found: %s\n' "$PYTHON" >&2
    exit 127
fi
export PYTHONPYCACHEPREFIX="${PYTHONPYCACHEPREFIX:-$HOME/.cache/holiday-display/pycache/$(hostname)}"
exec "$PYTHON" holiday_display.py "$@"
