# Phase 16j.4e — Restart preflight and process replacement

Baseline: Holiday Display Phase 16j.4d, with dgm-source-monitor 1.0.0.

## Restart preflight

Before invoking the restart callback, validate the settled change batch across
all selected roots. Compile changed regular Python files directly from bytes
with `compile(..., 'exec', dont_inherit=True)`. This honors Python source
encoding declarations without importing or executing the files and without
creating bytecode caches. Reject non-regular or redirected source paths.
A missing changed root module or package initializer blocks restart; deletion
of a nested non-initializer module is allowed because it may be intentional.
Changed seasonal configuration must be readable JSON with an object at its
root. An unavailable active seasons file also blocks restart.

Retain pending changes on validation failure and retry after a further quiet
interval. New changes or incomplete scans reset the shared settling interval.
Observation-only mode is unchanged. Logs name the offending path and error
class without including its source text. The application continues running
until validation succeeds. No new dependencies or changes to the standalone
Source Monitor package are required.

## Verification

Add four focused regression methods for invalid Python, invalid seasonal JSON,
missing required changed files and redirected sources, and unreadable or invalid
editable source files. A fifth test starts a disposable Python child process
with real filesystem monitoring and the actual `os.execv()` implementation.
It verifies the same PID, arguments (including spaces), working directory,
and cleanup/cancellation/destruction order after process replacement. Its
controller and Tk root are simulated; Pushover is disabled and no GPIO or live
GUI is used. The subprocess has a bounded timeout and uses temporary files.

Local verification (Python 3.13.5, source-monitor release source available via
PYTHONPATH, existing PySide6 test shim, no Astral): 25 focused tests passed;
882 total tests ran (six existing skips), 5790 statements and 1764 branches,
100% coverage. The adapter has 178 statements and 58 branches with full
coverage. Confirm with the normal Python 3.14 CI runner on the target system.

## Boundaries

Syntax and JSON-object checks are not an import test, dependency check, full
seasonal schema validation, or proof that a subsequent launch will succeed.
Nested deletions can still break imports; files may change after preflight;
metadata polling can miss certain writes, and Python's timestamp-based bytecode
cache can be stale after a same-size same-second edit. The existing watcher
monitors the resolved seasons target at startup; retargeting symlinks alone
is not guaranteed to be detected. Real GUI, GPIO and hardware restart testing
remain separate deployment checks. No automatic save of unsaved playlist edits
is introduced; use --no-auto-restart while editing.
